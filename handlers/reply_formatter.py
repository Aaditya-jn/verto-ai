# handlers/reply_formatter.py

VERDICT_EMOJI = {
    "REAL": "✅",
    "FAKE": "❌",
    "MISLEADING": "⚠️",
    "UNVERIFIED": "❓"
}

VERDICT_LABEL = {
    "REAL": "Verified Real News",
    "FAKE": "Fake News Detected",
    "MISLEADING": "Possibly Misleading News",
    "UNVERIFIED": "Could Not Verify"
}

NUMBER_EMOJI = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]

CLAIM_TYPE_ICON = {
    "Political": "🏛️",
    "Health": "⚕️",
    "Communal": "⚠️",
    "Celebrity": "🎬",
    "Sports": "🏏",
    "Disaster/Emergency": "🚨",
    "General": "📰"
}

CLAIM_TYPE_ALIASES = {
    "politics": "Political",
    "healthcare": "Health",
    "religion": "Communal",
    "caste": "Communal",
    "community": "Communal",
    "entertainment": "Celebrity",
    "sport": "Sports",
    "disaster": "Disaster/Emergency",
    "emergency": "Disaster/Emergency",
    "disaster-emergency": "Disaster/Emergency"
}


def _normalize_claim_type(claim_type: str) -> str:
    value = str(claim_type or "General").strip()
    for canonical in CLAIM_TYPE_ICON:
        if value.lower() == canonical.lower():
            return canonical
    return CLAIM_TYPE_ALIASES.get(value.lower(), "General")


def format_english_verdict(verdict: str, explanation: str, evidence: str,
                            sources: list, confidence: str, hashtags: str,
                            claim_type: str = "General") -> str:
    emoji = VERDICT_EMOJI.get(verdict.upper(), "❓")
    claim_type = _normalize_claim_type(claim_type)
    type_icon = CLAIM_TYPE_ICON[claim_type]
    sources_text = "\n".join([f"• {s}" for s in sources]) if sources else "• No verified source found."

    return f"""{type_icon} {claim_type} Claim

{emoji} {verdict.upper()}

{explanation}

🔍 Supportive Evidence (Based on Available Reports):
{evidence}

📚 Sources:
{sources_text}

⚠️ Note: This content is shared only for analysis. Spreading unverified claims can contribute to misinformation.

{hashtags}"""


def _claim_preview(text: str, limit: int = 100) -> str:
    preview = " ".join((text or "").split())
    if len(preview) <= limit:
        return preview
    return preview[:limit].rstrip() + "..."


def format_multi_claim_verdict(claims: list) -> str:
    """Format one numbered section per claim for multi-claim messages."""
    header = f"📋 This message contains {len(claims)} claims:"
    sections = []

    for index, claim in enumerate(claims, 1):
        if not isinstance(claim, dict):
            claim = {"claim_text": str(claim)}

        verdict = str(claim.get("verdict", "UNVERIFIED")).upper()
        emoji = VERDICT_EMOJI.get(verdict, "❓")
        claim_type = _normalize_claim_type(claim.get("claim_type", "General"))
        type_icon = CLAIM_TYPE_ICON[claim_type]
        preview = _claim_preview(claim.get("claim_text", "")) or "(claim text unavailable)"
        explanation = (claim.get("explanation") or "No explanation available.").strip()
        number = NUMBER_EMOJI[index - 1] if index <= len(NUMBER_EMOJI) else f"{index}."

        sections.append(
            f"{number} {preview}\n{type_icon} {claim_type} Claim\n{emoji} {verdict} — {explanation}"
        )

    return header + "\n\n" + "\n\n".join(sections)
