# utils/user_tracker.py
import json
import os
import re
from datetime import datetime, timezone

USERS_FILE = os.getenv("USER_STATS_FILE", "users.json")
_LOG_USER_RE = re.compile(r"\[(whatsapp:[^\]]+|tg:[^\]]+)\]\s+(?:TELEGRAM_)?WEBHOOK_RECEIVED")


def _load() -> dict:
    if not os.path.exists(USERS_FILE):
        return {"whatsapp": {}, "telegram": {}}
    try:
        with open(USERS_FILE) as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"whatsapp": {}, "telegram": {}}
        data.setdefault("whatsapp", {})
        data.setdefault("telegram", {})
        return data
    except Exception:
        return {"whatsapp": {}, "telegram": {}}


def _save(store: dict) -> None:
    with open(USERS_FILE, "w") as f:
        json.dump(store, f, indent=2)


def _channel_for(user_key: str) -> str | None:
    if user_key.startswith("whatsapp:"):
        return "whatsapp"
    if user_key.startswith("tg:"):
        return "telegram"
    return None


def record_user(user_key: str) -> None:
    """Persist a unique WhatsApp or Telegram user ID if not already recorded."""
    if not user_key:
        return
    channel = _channel_for(user_key)
    if not channel:
        return

    store = _load()
    if user_key not in store[channel]:
        store[channel][user_key] = datetime.now(timezone.utc).isoformat()
        _save(store)


def seed_from_activity_log(log_path: str = "logs/activity.log") -> int:
    """Backfill historical users from activity.log without overwriting existing entries."""
    if not os.path.exists(log_path):
        return 0

    store = _load()
    added = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    with open(log_path, errors="ignore") as f:
        for line in f:
            m = _LOG_USER_RE.search(line)
            if not m:
                continue
            user_key = m.group(1)
            channel = _channel_for(user_key)
            if channel and user_key not in store[channel]:
                store[channel][user_key] = now_iso
                added += 1

    if added:
        _save(store)
    return added


def get_user_stats() -> dict:
    """Return unique user counts across WhatsApp, Telegram, and combined."""
    store = _load()
    wa_count = len(store.get("whatsapp", {}))
    tg_count = len(store.get("telegram", {}))
    return {
        "whatsapp_users": wa_count,
        "telegram_users": tg_count,
        "total_users": wa_count + tg_count,
    }
