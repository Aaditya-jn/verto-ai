# main.py
import os
import json
from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging
import traceback
from typing import Awaitable, Callable
import httpx
from fastapi import FastAPI, HTTPException, Request
from twilio.rest import Client

from handlers.sandbox_handler import (
    is_activation_message,
    is_language_selection,
    ACTIVATION_REPLY,
    TELEGRAM_ACTIVATION_REPLY,
    LANGUAGE_CONFIRMED,
    LOCALITY_PROMPT,
    LOCALITY_CONFIRMED
)
from handlers.media_handler import download_twilio_media, get_media_category
from handlers.telegram_handler import (
    TELEGRAM_MAX_FILE_BYTES,
    download_telegram_media,
    extract_telegram_payload,
    send_telegram_message,
    send_telegram_typing,
)
from handlers.reply_formatter import format_english_verdict, format_multi_claim_verdict
from utils.language_store import get_user_language, set_user_language
from utils.language_store_extended import get_profile, save_profile, get_users_by_locality
from utils.claim_tracker import track_fake_claim, already_alerted, mark_alerted
from utils.user_tracker import record_user, get_user_stats, seed_from_activity_log
from contextlib import asynccontextmanager
from utils.logger import log, logger
from agent.deep_agent import run_detector_agent, startup_mcp, shutdown_mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup: backfill historical users and initialize MCP client once
    seed_from_activity_log()
    await startup_mcp()
    yield
    # shutdown: close MCP client
    await shutdown_mcp()


app = FastAPI(lifespan=lifespan)
twilio_client = Client(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))

# Number of reports needed before a locality alert is sent (kept low for the demo)
THRESHOLD = 2


async def check_url_active(url: str, client: httpx.AsyncClient) -> bool:
    """Verify if a URL is active (returns 2xx or 3xx status)."""
    try:
        # Use HEAD first for speed
        resp = await client.head(url, timeout=2.0, follow_redirects=True)
        if resp.status_code in range(200, 400):
            return True
        # Fallback to GET for servers that block HEAD (like Cloudflare or some media sites)
        resp = await client.get(url, timeout=2.0, follow_redirects=True)
        return resp.status_code in range(200, 400)
    except Exception:
        return False


async def filter_sources_alive(sources: list[str]) -> list[str]:
    """Filter out dead or 404 URLs from the source list in parallel."""
    if not sources or sources == ["No verified source found."]:
        return sources
        
    async with httpx.AsyncClient(headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}) as client:
        tasks = [check_url_active(url, client) for url in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        active_sources = []
        for url, is_alive in zip(sources, results):
            if is_alive is True:
                active_sources.append(url)
                
        if not active_sources:
            return ["No verified source found."]
        return active_sources


WHATSAPP_CHAR_LIMIT = 1550


def _split_whatsapp_message(body: str, limit: int = WHATSAPP_CHAR_LIMIT) -> list[str]:
    """Split a long reply into chunks under Twilio's 1600-character limit."""
    text = (body or "").strip()
    if len(text) <= limit:
        return [text] if text else [""]

    chunks: list[str] = []
    while len(text) > limit:
        split_at = text.rfind("\n\n", 0, limit)
        if split_at == -1:
            split_at = text.rfind("\n", 0, limit)
        if split_at == -1:
            split_at = text.rfind(" ", 0, limit)
        if split_at <= 0:
            split_at = limit

        chunks.append(text[:split_at].rstrip())
        text = text[split_at:].lstrip()

    if text:
        chunks.append(text)
    return chunks


def send_whatsapp(to: str, body: str):
    for chunk in _split_whatsapp_message(body):
        twilio_client.messages.create(
            from_=os.getenv("TWILIO_WHATSAPP_FROM"),
            to=to,
            body=chunk
        )


async def send_whatsapp_typing(message_sid: str) -> None:
    """Trigger WhatsApp typing indicator (and read receipt) via Twilio's Indicators API."""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if not message_sid or not account_sid or not auth_token:
        return
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(
                "https://messaging.twilio.com/v3/Indicators/Typing.json",
                json={"channel": "WHATSAPP", "messageId": message_sid},
                auth=(account_sid, auth_token),
            )
    except Exception:
        pass  # Typing indicator is best-effort


async def _keep_typing(typing_fn: Callable[[], Awaitable[None]], interval_sec: float = 20.0) -> None:
    """Periodically re-trigger a channel typing indicator until cancelled."""
    while True:
        await typing_fn()
        await asyncio.sleep(interval_sec)


def _looks_like_locality(text: str) -> bool:
    """Reject empty, overly long, or URL-bearing replies to the locality prompt."""
    text = text.strip()
    if not text or len(text) > 60:
        return False

    lowered = text.lower()
    if "http://" in lowered or "https://" in lowered or "www." in lowered:
        return False

    return len(text.split()) <= 6


def alert_locality_users(locality: str, claim_text: str, reporter_phone: str):
    """Track a fake claim and alert other users in the same locality once THRESHOLD is reached."""
    count = track_fake_claim(locality, claim_text)
    logger.info(f"📊 [CLAIM] Fake claim count for '{locality}' is now {count}")
    log("CLAIM_COUNT", reporter_phone, f"{locality} | count={count} | {claim_text[:80]}")

    if count < THRESHOLD:
        return

    if already_alerted(locality, claim_text):
        logger.info(f"🔁 [ALERT] Claim already alerted in '{locality}'; skipping to avoid spam.")
        log("LOCALITY_ALERT_SKIPPED", reporter_phone, "already_alerted")
        return

    recipients = get_users_by_locality(locality, exclude_phone=reporter_phone)
    if not recipients:
        logger.info(f"📭 [ALERT] No other users found in '{locality}' to alert.")
        log("LOCALITY_ALERT_SKIPPED", reporter_phone, "no_recipients")
        return

    preview = claim_text[:100]
    alert_message = (
        f"⚠️ Fake News Alert for {locality}\n\n"
        f"Multiple users have reported this claim as FAKE:\n"
        f"\"{preview}...\"\n\n"
        f"Please verify before sharing further."
    )

    sent = 0
    for phone in recipients:
        try:
            send_whatsapp(phone, alert_message)
            sent += 1
            log("LOCALITY_ALERT_SENT", phone, locality)
        except Exception as e:
            logger.error(f"❌ [ALERT] Failed to send alert to {phone}: {e}")
            log("LOCALITY_ALERT_ERROR", phone, str(e))

    if sent:
        mark_alerted(locality, claim_text)
        logger.info(f"🚨 [ALERT] Fake news alert sent to {sent}/{len(recipients)} users in '{locality}'.")
        log("LOCALITY_ALERT_TRIGGERED", reporter_phone, f"{locality} | sent={sent} | {claim_text[:80]}")
    else:
        logger.info(f"📭 [ALERT] Alert could not be sent to any user in '{locality}'.")


def extract_text_output(output_data) -> str:
    if isinstance(output_data, list):
        if len(output_data) > 0:
            first_item = output_data[0]
            if isinstance(first_item, dict) and "text" in first_item:
                return str(first_item["text"])
            elif hasattr(first_item, "text"):
                return str(first_item.text)
            else:
                return str(first_item)
        return ""
    return str(output_data)


async def process_fact_check(
    user_key: str,
    body: str,
    agent_input: str,
    send_reply: Callable[[str], Awaitable[None]],
    on_before_agent: Callable[[], Awaitable[None]] | None = None,
) -> str:
    """Shared fact-check, formatting, and translation pipeline for all messaging channels."""
    if on_before_agent:
        await on_before_agent()

    logger.debug(f"📋 [AGENT] Input: [ORIGINAL_USER_CONTENT_START] {body if body else agent_input} [ORIGINAL_USER_CONTENT_END]")

    # ── RUN DEEPAGENT ──────────────────────────────────────────────────────────
    try:
        result = await asyncio.wait_for(run_detector_agent(agent_input), timeout=180)
        raw_output = extract_text_output(result.get("output", ""))
        logger.debug(f"✅ [AGENT] Raw result: {raw_output}")
    except asyncio.TimeoutError:
        await send_reply("⚠️ Analysis timed out. Please try again with a shorter news snippet.")
        log("TIMEOUT", user_key)
        return "timeout"

    # ── PARSE AGENT OUTPUT ─────────────────────────────────────────────────────
    verdict = "UNVERIFIED"
    try:
        clean = raw_output.strip().strip("```json").strip("```").strip()
        parsed = json.loads(clean)

        if parsed.get("multi_claim") and isinstance(parsed.get("claims"), list) and parsed["claims"]:
            claims = parsed["claims"]
            verdict = "MULTI_CLAIM"
            logger.info(f"✅ [AGENT] Multi-claim verdict generated for {len(claims)} claims")
            english_reply = format_multi_claim_verdict(claims)
        else:
            verdict = parsed.get("verdict", "UNVERIFIED")
            logger.info(f"✅ [AGENT] Verdict generated: {verdict}")

            # Verify and filter sources to ensure no 404s are sent
            sources = await filter_sources_alive(parsed.get("sources", []))

            english_reply = format_english_verdict(
                verdict=verdict,
                explanation=parsed.get("explanation", ""),
                evidence=parsed.get("evidence", ""),
                sources=sources,
                confidence=parsed.get("confidence", "Low"),
                hashtags=parsed.get("hashtags", "#FactCheck"),
                claim_type=parsed.get("claim_type", "General")
            )
    except Exception:
        english_reply = raw_output if raw_output else "Could not analyze this news. Please try again."
        logger.info("✅ [AGENT] Verdict generated: UNVERIFIED")

    # ── SEND ENGLISH REPLY ─────────────────────────────────────────────────────
    await send_reply(english_reply)
    logger.info(f"📤 [AGENT] Reply sent to {user_key}")
    log("REPLY_SENT_EN", user_key, " ".join(english_reply.split())[:100])

    # ── TRANSLATE + SEND IN USER LANGUAGE ──────────────────────────────────────
    user_lang = get_user_language(user_key)
    if user_lang != "English":
        try:
            translate_result = await asyncio.wait_for(
                run_detector_agent(f"TRANSLATE_ONLY:{english_reply} TARGET_LANGUAGE:{user_lang}"),
                timeout=30
            )
            translated = extract_text_output(translate_result.get("output", "")).strip()
            if translated:
                await send_reply(translated)
                logger.info(f"📤 [AGENT] Reply sent to {user_key}")
                log("REPLY_SENT_TRANSLATED", user_key, user_lang)
        except Exception as e:
            log("TRANSLATE_ERROR", user_key, str(e))

    return verdict


@app.get("/stats")
async def user_stats():
    """Return unique user counts across WhatsApp and Telegram."""
    return get_user_stats()


@app.post("/test")
async def test_webhook(request: Request):
    form = await request.form()
    from_number = form.get("From", "")
    send_whatsapp(from_number, "Test reply works! ✅")
    return {"status": "test_ok"}


@app.post("/webhook")
async def webhook(request: Request):
    form = await request.form()
    from_number = form.get("From", "")
    message_sid = form.get("MessageSid", "")
    body = form.get("Body", "").strip()
    num_media = int(form.get("NumMedia", 0))
    media_url = form.get("MediaUrl0", "")
    media_type = form.get("MediaContentType0", "")

    async def _reply(text: str):
        await asyncio.to_thread(send_whatsapp, from_number, text)

    try:
        log("WEBHOOK_RECEIVED", from_number, f"Body: {' '.join(body.split())}, Media: {num_media}")
        record_user(from_number)

        # Locality onboarding disabled for submission.
        profile = {}

        # ── 1. LOCALITY RESPONSE (onboarding) ──────────────────────────────────────
        if False and profile.get("awaiting_locality"):
            locality = body.strip()
            if not _looks_like_locality(locality):
                send_whatsapp(from_number, LOCALITY_PROMPT)
                log("LOCALITY_REASKED", from_number, body[:60])
                return {"status": "locality_prompted"}

            save_profile(from_number, locality=locality, awaiting_locality=False)
            send_whatsapp(from_number, LOCALITY_CONFIRMED.format(locality=locality))
            logger.info(f"📍 [LOCALITY] Saved locality '{locality}' for {from_number}")
            log("LOCALITY_SET", from_number, locality)
            return {"status": "locality_set"}

        # ── 2. SANDBOX ACTIVATION ──────────────────────────────────────────────────
        if is_activation_message(body):
            send_whatsapp(from_number, ACTIVATION_REPLY)
            log("ACTIVATION", from_number)
            return {"status": "activation_sent"}

        # ── 3. LANGUAGE SELECTION + LOCALITY PROMPT ────────────────────────────────
        selected_lang = is_language_selection(body)
        if selected_lang:
            set_user_language(from_number, selected_lang)
            confirmation = LANGUAGE_CONFIRMED.get(selected_lang, f"✅ Language set to {selected_lang}.")
            send_whatsapp(from_number, confirmation)
            logger.info(f"🌐 [LANGUAGE] Language set to '{selected_lang}' for {from_number}")
            log("LANGUAGE_SET", from_number, selected_lang)
            return {"status": "language_set"}

        # ── 4. BACKWARD-COMPATIBLE LOCALITY PROMPT ─────────────────────────────────
        if False and not profile:
            saved_lang = get_user_language(from_number)
            save_profile(from_number, language=saved_lang, awaiting_locality=True)
            send_whatsapp(from_number, LOCALITY_PROMPT)
            logger.info(f"📍 [LOCALITY] Prompted existing user {from_number} for locality")
            log("LOCALITY_ASKED", from_number, "backward_compat")
            return {"status": "locality_prompted"}
        elif False and not profile.get("locality"):
            save_profile(from_number, awaiting_locality=True)
            send_whatsapp(from_number, LOCALITY_PROMPT)
            logger.info(f"📍 [LOCALITY] Profile for {from_number} has no locality; prompting")
            log("LOCALITY_ASKED", from_number, "missing_locality")
            return {"status": "locality_prompted"}

        # ── 5. BUILD AGENT INPUT ───────────────────────────────────────────────────
        if num_media > 0 and media_url:
            category = get_media_category(media_type)
            if category == "audio":
                send_whatsapp(from_number, "⚠️ Audio messages are not supported yet. Please send text, image, video, or PDF.")
                return {"status": "unsupported_media"}
            if category == "unknown":
                send_whatsapp(from_number, "⚠️ Unsupported file type. Please send text, image, video, or PDF.")
                return {"status": "unsupported_media"}

            await send_whatsapp_typing(message_sid)
            file_path = await asyncio.to_thread(download_twilio_media, media_url, media_type)
            logger.info(f"📁 [AGENT] Media received ({category}): {file_path}")
            agent_input = f"MEDIA_TYPE:{category} PATH:{file_path} TEXT:{body}"
        elif body:
            agent_input = body
        else:
            send_whatsapp(from_number, "Please send a news headline, image, video, or PDF to fact-check.")
            return {"status": "empty"}

        # ── 6-9. RUN SHARED FACT-CHECK PIPELINE IN BACKGROUND ──────────────────────
        # Return 200 OK immediately so Twilio does not time out and retry the webhook.
        asyncio.create_task(_handle_whatsapp_fact_check(from_number, message_sid, body, agent_input, _reply))
        return {"status": "accepted"}

    except Exception as e:
        logger.error(f"❌ [ERROR] {str(e)}")
        logger.debug(traceback.format_exc())
        log("ERROR", from_number, traceback.format_exc())
        try:
            send_whatsapp(from_number, "⚠️ Something went wrong on the server. Please try again later.")
        except Exception:
            pass  # Failsafe
        return {"status": "error"}


async def _handle_whatsapp_fact_check(
    from_number: str,
    message_sid: str,
    body: str,
    agent_input: str,
    reply_fn: Callable[[str], Awaitable[None]],
) -> None:
    """Run WhatsApp fact-checking in the background after acknowledging Twilio."""
    typing_task = (
        asyncio.create_task(_keep_typing(lambda: send_whatsapp_typing(message_sid), interval_sec=20.0))
        if message_sid
        else None
    )
    try:
        verdict = await process_fact_check(from_number, body, agent_input, reply_fn)
        if verdict == "timeout":
            return

        # Locality alerts disabled for submission.
        if False and str(verdict).strip().upper() == "FAKE":
            user_profile = get_profile(from_number)
            locality = user_profile.get("locality")
            claim_text = body.strip()

            if not locality:
                logger.info(f"📍 [LOCALITY] No locality saved for {from_number}; skipping locality alert.")
                log("LOCALITY_ALERT_SKIPPED", from_number, "no_locality")
            elif not claim_text:
                logger.info(f"📍 [LOCALITY] Empty claim text for {from_number}; skipping locality alert.")
                log("LOCALITY_ALERT_SKIPPED", from_number, "empty_claim")
            else:
                alert_locality_users(locality, claim_text, from_number)
    except Exception as e:
        logger.error(f"❌ [ERROR] {str(e)}")
        logger.debug(traceback.format_exc())
        log("ERROR", from_number, traceback.format_exc())
        try:
            await reply_fn("⚠️ Something went wrong on the server. Please try again later.")
        except Exception:
            pass
    finally:
        if typing_task:
            typing_task.cancel()


async def _handle_telegram_payload(payload: dict) -> None:
    """Process a normalized Telegram message in the background."""
    chat_id = payload["chat_id"]
    user_key = payload["user_key"]
    body = payload["text"]
    media_file_id = payload["media_file_id"]
    media_category = payload["media_category"]
    default_ext = payload["default_ext"]
    file_size = payload["file_size"]

    async def _reply(text: str):
        await send_telegram_message(chat_id, text)

    try:
        log("TELEGRAM_WEBHOOK_RECEIVED", user_key, f"Body: {' '.join(body.split())}, Media: {media_category or 'none'}")
        record_user(user_key)

        if not media_file_id and is_activation_message(body):
            await _reply(TELEGRAM_ACTIVATION_REPLY)
            log("ACTIVATION", user_key)
            return

        selected_lang = is_language_selection(body) if not media_file_id else None
        if selected_lang:
            set_user_language(user_key, selected_lang)
            confirmation = LANGUAGE_CONFIRMED.get(selected_lang, f"✅ Language set to {selected_lang}.")
            await _reply(confirmation)
            logger.info(f"🌐 [LANGUAGE] Language set to '{selected_lang}' for {user_key}")
            log("LANGUAGE_SET", user_key, selected_lang)
            return

        if media_file_id:
            if media_category == "audio":
                await _reply("⚠️ Audio messages are not supported yet. Please send text, image, video, or PDF.")
                return
            if media_category == "unknown":
                await _reply("⚠️ Unsupported file type. Please send text, image, video, or PDF.")
                return
            if file_size and file_size > TELEGRAM_MAX_FILE_BYTES:
                await _reply("⚠️ This file exceeds Telegram's 20 MB bot limit. Please send a shorter clip or smaller file.")
                return

            await send_telegram_typing(chat_id)
            try:
                file_path = await download_telegram_media(media_file_id, default_ext)
            except ValueError as size_err:
                await _reply(f"⚠️ {size_err}")
                return
            logger.info(f"📁 [AGENT] Telegram media received ({media_category}): {file_path}")
            agent_input = f"MEDIA_TYPE:{media_category} PATH:{file_path} TEXT:{body}"
        elif body:
            agent_input = body
        else:
            await _reply("Please send a news headline, image, video, or PDF to fact-check.")
            return

        await process_fact_check(
            user_key=user_key,
            body=body,
            agent_input=agent_input,
            send_reply=_reply,
            on_before_agent=lambda: send_telegram_typing(chat_id),
        )
    except Exception as e:
        logger.error(f"❌ [TELEGRAM ERROR] {str(e)}")
        logger.debug(traceback.format_exc())
        log("ERROR", user_key, traceback.format_exc())
        try:
            await _reply("⚠️ Something went wrong on the server. Please try again later.")
        except Exception:
            pass


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    expected_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
    if expected_secret:
        received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if received_secret != expected_secret:
            raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret")

    update = await request.json()
    payload = extract_telegram_payload(update)
    if payload:
        asyncio.create_task(_handle_telegram_payload(payload))

    return {"ok": True}
