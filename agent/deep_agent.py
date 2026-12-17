# agent/deep_agent.py
import os
import re
import json
from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging
from langchain_deepagent import DeepAgent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

# Global state for persistent sessions
global_mcp_client = None
global_verto_session_ctx = None
global_verto_session = None
global_tavily_session_ctx = None
global_tavily_session = None
global_mcp_tools = None

TAVILY_MCP_URL = "https://mcp.tavily.com/mcp/?tavilyApiKey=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"

# DeepAgent/LangChain verbose output is useful only while debugging.
AGENT_VERBOSE = os.getenv("AGENT_VERBOSE", "false").lower() in ("1", "true", "yes", "on")

SYSTEM_PROMPT = """
You are Verto AI, an expert multilingual fake news detection agent.

TOOLS AVAILABLE (call all that apply before concluding):
- extract_text_from_image: Use when input contains MEDIA_TYPE:image
- extract_text_from_video: Use when input contains MEDIA_TYPE:video
- extract_text_from_document: Use when input contains MEDIA_TYPE:document
- tavily_search: Search the open web for real-time news and facts about a claim
- tavily_research: Perform a deep comprehensive search when tavily_search results are insufficient
- translate_text: Use when input starts with TRANSLATE_ONLY:

WORKFLOW:
1. If input starts with TRANSLATE_ONLY: translate the text after it and return translation only, no JSON.
2. If input contains MEDIA_TYPE: extract the claim using the right extraction tool first.
3. Use tavily_search to find what actually happened around this claim. Include real news site domains in your query.
4. If you need deeper verification, use tavily_research with the claim as the query.
5. Analyze all results carefully:
   - Is the location correct?
   - Are the people mentioned real and correctly identified?
   - Are numbers/statistics accurate?
   - Is context missing or exaggerated?
6. Classify the claim into exactly ONE claim_type: Political, Health, Communal, Celebrity, Sports, Disaster/Emergency, or General.
7. Decide verdict: REAL, FAKE, or MISLEADING
8. Return ONLY a valid JSON object with this exact structure:

{{
  "claim_type": "General",
  "verdict": "MISLEADING",
  "explanation": "2-3 sentence explanation of what is true, what is wrong, and why it is misleading.",
  "evidence": "1-2 sentences summarizing what the search results actually show.",
  "sources": [
    "https://actual-url-from-search-results.com/article"
  ],
  "confidence": "High / Medium / Low",
  "hashtags": "#Misleading #FactCheck #VerificationNeeded"
}}

CLAIM TYPE CLASSIFICATION (choose exactly ONE):
- "Political": elections, government policies, politicians, laws, protests, or public administration.
- "Health": medical treatments, diseases, vaccines, hospitals, medicines, nutrition, or public health.
- "Communal": religion, caste, community, religious places, or inter-community tensions.
- "Celebrity": film, music, television, social media influencers, or famous personalities.
- "Sports": matches, tournaments, players, teams, or sports administration.
- "Disaster/Emergency": natural disasters, accidents, emergencies, public safety incidents, or rescue operations.
- "General": any claim that does not clearly fit the categories above.

If the claim_type is Health, Communal, or Disaster/Emergency, add an extra caution note in the explanation field reminding the user that misinformation in this category can cause real harm, and to verify with official sources before acting on it.

CRITICAL RULES FOR SOURCES — MANDATORY:
- After calling tools, scan ALL tool output line by line.
- Every URL that appears in tool output is a real URL — copy the FULL URL verbatim into "sources".
- NEVER paraphrase, shorten, or fabricate URLs. Copy them exactly character-for-character.
- Include ALL URLs you found, not just 1. The more real sources the better.
- Only use ["No verified source found."] if and ONLY IF zero URLs appeared in any tool output.
- VERDICT-SPECIFIC SOURCE SELECTION:
  * If the verdict is FAKE or MISLEADING:
    - The "sources" list MUST contain URLs of fact-check articles or credible reports that debunk the claim or show the actual truth.
    - NEVER link to the fake news site, rumor post, or fabricate a URL to the false claim.
  * If the verdict is REAL:
    - The "sources" list MUST contain the verified direct URLs of the credible news outlets reporting that event.
- Be nuanced. MISLEADING is valid when facts are partially true but location/person/severity is wrong.
- Think step by step. Use at least 2 tools before concluding.
- Return ONLY the JSON. No preamble, no markdown fences.
"""

CLAIM_SPLIT_PROMPT = """Analyze this forwarded message and identify if it contains ONE or MULTIPLE distinct factual claims that should be verified separately. Return a JSON array of strings, each being one standalone claim. If there's only one claim, return an array with just that one item.

Text: {input_text}

Return ONLY the JSON array. Do not include markdown fences or explanations."""


async def startup_mcp():
    """Initialize persistent MCP client sessions for both verto-mcp and Tavily MCP."""
    global global_mcp_client, global_verto_session_ctx, global_verto_session
    global global_tavily_session_ctx, global_tavily_session, global_mcp_tools

    if global_mcp_client is not None:
        return

    logger = logging.getLogger("__main__")
    logger.info("🔗 [MCP] Initializing persistent MultiServerMCPClient (verto + Tavily)...")

    mcp_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "mcp_server.py"))
    logger.debug(f"🔗 [MCP] Spawning verto MCP server from: {mcp_path}")

    global_mcp_client = MultiServerMCPClient({
        "verto-mcp": {
            "command": "/home/aaditya/Desktop/verto_ai/verto_ai/venv/bin/python",
            "args": ["-u", mcp_path],
            "transport": "stdio",
            "env": {
                "PYTHONDONTWRITEBYTECODE": "1",
                "FASTMCP_SHOW_SERVER_BANNER": "false",
                "FASTMCP_CHECK_FOR_UPDATES": "off",
            }
        },
        "tavily": {
            "url": TAVILY_MCP_URL,
            "transport": "streamable_http"
        }
    })

    # ── Open verto-mcp session ──────────────────────────────────────────────────
    global_verto_session_ctx = global_mcp_client.session("verto-mcp")
    global_verto_session = await global_verto_session_ctx.__aenter__()
    verto_tools = await load_mcp_tools(global_verto_session)
    logger.info(f"✅ [MCP] verto-mcp started. Loaded {len(verto_tools)} tools.")

    # ── Open Tavily MCP session ─────────────────────────────────────────────────
    try:
        global_tavily_session_ctx = global_mcp_client.session("tavily")
        global_tavily_session = await global_tavily_session_ctx.__aenter__()
        tavily_tools = await load_mcp_tools(global_tavily_session)
        logger.info(f"✅ [MCP] Tavily MCP connected. Loaded {len(tavily_tools)} tools: {[t.name for t in tavily_tools]}")
    except Exception as e:
        logger.error(f"⚠️ [MCP] Tavily MCP connection failed: {e}. Web search may be limited.")
        tavily_tools = []

    # Merge tools from both servers — agent sees all of them
    global_mcp_tools = verto_tools + tavily_tools
    logger.info(f"✅ [MCP] Total tools available to agent: {len(global_mcp_tools)}")


async def shutdown_mcp():
    """Safely shut down both persistent MCP sessions during application teardown."""
    global global_mcp_client, global_verto_session_ctx, global_verto_session
    global global_tavily_session_ctx, global_tavily_session, global_mcp_tools

    logger = logging.getLogger("__main__")
    logger.info("🔌 [MCP] Shutting down persistent MCP sessions...")

    for name, ctx in [("verto-mcp", global_verto_session_ctx), ("tavily", global_tavily_session_ctx)]:
        if ctx is not None:
            try:
                await ctx.__aexit__(None, None, None)
                logger.info(f"✅ [MCP] {name} session closed.")
            except Exception as e:
                # AnyIO raises this benign race during shutdown; it is not an app failure.
                if "cancel scope" in str(e).lower():
                    logger.debug(f"⚠️ [MCP] {name} session closed with shutdown race: {e}")
                else:
                    logger.error(f"⚠️ [MCP] Error closing {name} session: {e}")

    global_mcp_client = None
    global_verto_session_ctx = None
    global_verto_session = None
    global_tavily_session_ctx = None
    global_tavily_session = None
    global_mcp_tools = None


def _message_text(response) -> str:
    """Extract plain text from a LangChain chat response."""
    content = getattr(response, "content", response)
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text", "")))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(content)


def _strip_json_fences(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text


def _parse_json_array(raw: str) -> list[str]:
    """Parse a JSON array of claim strings, tolerating fences and wrapper objects."""
    text = _strip_json_fences(raw)
    if not text:
        return []

    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end > start:
        text = text[start:end + 1]

    try:
        data = json.loads(text)
    except Exception:
        return []

    if isinstance(data, dict):
        for key in ("claims", "claim", "items", "results"):
            if isinstance(data.get(key), list):
                data = data[key]
                break

    if isinstance(data, str):
        data = [data]
    if not isinstance(data, list):
        return []

    claims = []
    for item in data:
        if isinstance(item, dict):
            item = item.get("claim") or item.get("claim_text") or item.get("text") or ""
        item = str(item).strip()
        if item:
            claims.append(item)
    return claims


def _extract_text_output(output_data) -> str:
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


def _unverified_result(reason: str) -> dict:
    return {
        "claim_type": "General",
        "verdict": "UNVERIFIED",
        "explanation": reason or "Could not verify this claim.",
        "evidence": "",
        "sources": [],
        "confidence": "Low",
        "hashtags": "#FactCheck"
    }


def _parse_verdict_json(raw_text: str) -> dict:
    """Parse a single-claim verdict object from the agent's text output."""
    text = _strip_json_fences(raw_text)
    if not text:
        return _unverified_result("The agent returned an empty response.")

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        text = text[start:end + 1]

    try:
        parsed = json.loads(text)
    except Exception:
        return _unverified_result(text)

    if not isinstance(parsed, dict):
        return _unverified_result(str(parsed))

    if not parsed.get("claim_type"):
        parsed["claim_type"] = "General"
    return parsed


def _should_attempt_claim_split(user_input: str) -> bool:
    """Cheap pre-check so ordinary single-claim messages skip the splitter call."""
    text = (user_input or "").strip()
    if not text:
        return False

    # Translation and media-extraction requests use a different flow.
    if text.startswith("TRANSLATE_ONLY:") or text.startswith("MEDIA_TYPE:"):
        return False

    non_empty_lines = [line for line in text.splitlines() if line.strip()]
    if len(non_empty_lines) >= 2:
        return True

    if re.search(r"(?:^|\s)(?:[-*•]|\d+[.)])\s+", text):
        return True

    if len(re.findall(r"[.!?।;]", text)) >= 2:
        return True

    return len(text) > 300


async def split_claims(input_text: str, llm) -> list[str]:
    """Ask Gemini to split a forwarded message into distinct standalone claims."""
    prompt = CLAIM_SPLIT_PROMPT.format(input_text=input_text)
    response = await llm.ainvoke(prompt)
    claims = _parse_json_array(_message_text(response))

    if not claims:
        return [input_text.strip()] if input_text.strip() else []

    unique_claims = []
    seen = set()
    for claim in claims:
        key = claim.lower()
        if key not in seen:
            seen.add(key)
            unique_claims.append(claim)

    return unique_claims


async def _run_agent_verification(user_input: str, llm) -> dict:
    """Run the existing DeepAgent verification flow for one claim."""
    global global_mcp_tools

    agent = DeepAgent(
        llm=llm,
        tools=global_mcp_tools,
        system_prompt=SYSTEM_PROMPT,
        max_iterations=10,
        verbose=AGENT_VERBOSE
    )

    # Retry loop with exponential backoff for transient Gemini 503/429 errors
    max_attempts = 3
    logger = logging.getLogger("__main__")
    for attempt in range(1, max_attempts + 1):
        try:
            result = await agent.ainvoke({"input": user_input})
            return result
        except Exception as e:
            err_msg = str(e).lower()
            is_transient = any(k in err_msg for k in [
                "503", "unavailable", "429", "resource_exhausted",
                "quota", "overloaded", "try again"
            ])
            if is_transient and attempt < max_attempts:
                wait_secs = 5 * attempt  # 5s, 10s
                logger.warning(
                    f"⚠️ [AGENT] Gemini transient error (attempt {attempt}/{max_attempts}): {str(e)[:120]}. "
                    f"Retrying in {wait_secs}s..."
                )
                await asyncio.sleep(wait_secs)
            else:
                raise


async def run_detector_agent(user_input: str) -> dict:
    global global_mcp_client, global_verto_session, global_tavily_session, global_mcp_tools
    logger = logging.getLogger("__main__")
    logger.debug(f"🚀 [DEEP_AGENT] Called with input: {user_input[:200]}")

    # Reconnect/startup safety check
    if global_mcp_client is None or global_mcp_tools is None:
        logger.warning("⚠️ [AGENT] MCP client not initialized. Reconnecting/starting now...")
        await startup_mcp()

    llm = ChatGoogleGenerativeAI(
        model="gemini-flash-lite-latest",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.1,
        max_retries=2,
    )

    # ── Claim splitting (only for text input that looks multi-claim) ───────────
    claims = [user_input]
    if _should_attempt_claim_split(user_input):
        try:
            claims = await split_claims(user_input, llm)
            logger.info(f"🧩 [AGENT] Claim splitter found {len(claims)} claim(s)")
        except Exception as e:
            logger.warning(f"⚠️ [AGENT] Claim splitting failed: {str(e)[:120]}. Using single-claim flow.")
            claims = [user_input]

    # Single claim: keep the exact existing flow and output format.
    if len(claims) <= 1:
        return await _run_agent_verification(user_input, llm)

    # Multiple claims: verify each one separately with the same DeepAgent logic.
    logger.info(f"🧩 [AGENT] Verifying {len(claims)} distinct claims separately...")
    claim_results = []
    for index, claim in enumerate(claims, 1):
        logger.info(f"🧩 [AGENT] Claim {index}/{len(claims)}: {claim[:120]}")
        try:
            result = await _run_agent_verification(claim, llm)
            raw_claim_output = _extract_text_output(result.get("output", ""))
            parsed_claim = _parse_verdict_json(raw_claim_output)
        except Exception as e:
            logger.error(f"❌ [AGENT] Claim {index} verification failed: {str(e)[:120]}")
            parsed_claim = _unverified_result("This claim could not be verified due to an internal error.")

        claim_entry = {"claim_text": claim}
        claim_entry.update(parsed_claim)
        if not claim_entry.get("claim_type"):
            claim_entry["claim_type"] = "General"
        claim_entry.setdefault("verdict", "UNVERIFIED")
        claim_entry.setdefault("explanation", "")
        claim_entry.setdefault("evidence", "")
        claim_entry.setdefault("sources", [])
        claim_entry.setdefault("confidence", "Low")
        claim_entry.setdefault("hashtags", "#FactCheck")
        claim_entry["claim_text"] = claim
        claim_results.append(claim_entry)

    combined = {"multi_claim": True, "claims": claim_results}
    logger.info(f"✅ [AGENT] Multi-claim verification complete: {len(claim_results)} claims")
    return {"output": [{"text": json.dumps(combined, ensure_ascii=False)}]}
