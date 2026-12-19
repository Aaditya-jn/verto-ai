# handlers/telegram_handler.py
import os
import uuid
import httpx

from handlers.media_handler import MIME_TO_EXT, get_media_category
from utils.logger import logger

TELEGRAM_MAX_MESSAGE_LENGTH = 4096
TELEGRAM_MAX_FILE_BYTES = 20 * 1024 * 1024  # 20 MB Bot API download limit


def _get_bot_token() -> str:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    return token


def _api_url(method: str) -> str:
    return f"https://api.telegram.org/bot{_get_bot_token()}/{method}"


def _split_message(text: str, limit: int = TELEGRAM_MAX_MESSAGE_LENGTH) -> list[str]:
    """Split text into chunks within Telegram's 4096-character limit."""
    if len(text) <= limit:
        return [text]

    chunks = []
    remaining = text
    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit)
        if split_at <= 0:
            split_at = remaining.rfind(" ", 0, limit)
        if split_at <= 0:
            split_at = limit
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


async def send_telegram_message(chat_id: int | str, text: str) -> None:
    """Send a text message (chunked if needed) via Telegram Bot API."""
    if not text:
        return

    url = _api_url("sendMessage")
    async with httpx.AsyncClient(timeout=20.0) as client:
        for chunk in _split_message(text):
            resp = await client.post(url, json={"chat_id": chat_id, "text": chunk})
            if resp.status_code != 200:
                logger.error(f"❌ [TELEGRAM] sendMessage failed ({resp.status_code}): {resp.text}")
                resp.raise_for_status()


async def send_telegram_typing(chat_id: int | str) -> None:
    """Show the 'typing...' indicator in Telegram."""
    try:
        url = _api_url("sendChatAction")
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(url, json={"chat_id": chat_id, "action": "typing"})
    except Exception:
        pass


async def download_telegram_media(file_id: str, default_ext: str = ".bin") -> str:
    """Download a Telegram file via getFile to a unique /tmp path."""
    token = _get_bot_token()
    async with httpx.AsyncClient(timeout=30.0) as client:
        meta_resp = await client.get(_api_url("getFile"), params={"file_id": file_id})
        meta_resp.raise_for_status()
        meta_json = meta_resp.json()
        if not meta_json.get("ok"):
            raise RuntimeError(f"Telegram getFile failed: {meta_json}")

        file_info = meta_json["result"]
        file_size = file_info.get("file_size", 0)
        if file_size and file_size > TELEGRAM_MAX_FILE_BYTES:
            raise ValueError("File exceeds Telegram's 20 MB bot download limit.")

        remote_path = file_info["file_path"]
        _, ext = os.path.splitext(remote_path)
        ext = ext or default_ext

        download_url = f"https://api.telegram.org/file/bot{token}/{remote_path}"
        file_resp = await client.get(download_url)
        file_resp.raise_for_status()

        local_path = f"/tmp/verto_tg_{uuid.uuid4().hex}{ext}"
        with open(local_path, "wb") as f:
            f.write(file_resp.content)
        return local_path


def extract_telegram_payload(update: dict) -> dict | None:
    """Normalize a Telegram Update dict into a common payload dict, or None if not a message."""
    message = update.get("message") or update.get("edited_message")
    if not isinstance(message, dict):
        return None

    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if chat_id is None:
        return None

    text = (message.get("text") or message.get("caption") or "").strip()
    media_file_id = None
    media_category = None
    default_ext = ".bin"
    file_size = 0

    if message.get("photo"):
        largest_photo = message["photo"][-1]
        media_file_id = largest_photo.get("file_id")
        media_category = "image"
        default_ext = ".jpg"
        file_size = largest_photo.get("file_size", 0)
    elif message.get("video"):
        video = message["video"]
        media_file_id = video.get("file_id")
        media_category = "video"
        default_ext = MIME_TO_EXT.get(video.get("mime_type", ""), ".mp4")
        file_size = video.get("file_size", 0)
    elif message.get("animation"):
        anim = message["animation"]
        media_file_id = anim.get("file_id")
        media_category = "video"
        default_ext = ".mp4"
        file_size = anim.get("file_size", 0)
    elif message.get("document"):
        doc = message["document"]
        mime_type = doc.get("mime_type", "")
        media_file_id = doc.get("file_id")
        media_category = get_media_category(mime_type)
        default_ext = MIME_TO_EXT.get(mime_type, ".bin")
        file_size = doc.get("file_size", 0)
    elif message.get("voice") or message.get("audio"):
        audio_obj = message.get("voice") or message.get("audio")
        media_file_id = audio_obj.get("file_id")
        media_category = "audio"

    return {
        "chat_id": chat_id,
        "user_key": f"tg:{chat_id}",
        "text": text,
        "media_file_id": media_file_id,
        "media_category": media_category,
        "default_ext": default_ext,
        "file_size": file_size,
    }
