# utils/claim_tracker.py
import json
import os
import re

TRACKER_FILE = os.getenv("CLAIM_TRACKER_FILE", "claim_tracker.json")
SIMILARITY_WORDS = 15


def _load() -> dict:
    if not os.path.exists(TRACKER_FILE):
        return {}
    with open(TRACKER_FILE) as f:
        return json.load(f)


def _save(store: dict):
    with open(TRACKER_FILE, "w") as f:
        json.dump(store, f, indent=2)


def normalize_claim(text: str) -> str:
    """Lowercase, strip punctuation, and keep the first 15 words as a similarity key."""
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").lower())
    words = cleaned.split()
    return " ".join(words[:SIMILARITY_WORDS])


def _locality_key(locality: str) -> str:
    return (locality or "").strip().lower()


def _get_entry(store: dict, locality: str, claim_text: str, create: bool = False):
    locality_key = _locality_key(locality)
    claim_key = normalize_claim(claim_text)
    if not locality_key or not claim_key:
        return None

    if create:
        store.setdefault(locality_key, {})
        store[locality_key].setdefault(claim_key, {"count": 0, "alerted": False})

    return store.get(locality_key, {}).get(claim_key)


def track_fake_claim(locality: str, claim_text: str) -> int:
    store = _load()
    entry = _get_entry(store, locality, claim_text, create=True)
    if entry is None:
        return 0

    entry["count"] = entry.get("count", 0) + 1
    _save(store)
    return entry["count"]


def already_alerted(locality: str, claim_text: str) -> bool:
    entry = _get_entry(_load(), locality, claim_text)
    return bool(entry and entry.get("alerted"))


def mark_alerted(locality: str, claim_text: str):
    store = _load()
    entry = _get_entry(store, locality, claim_text, create=True)
    if entry is None:
        return
    entry["alerted"] = True
    _save(store)
