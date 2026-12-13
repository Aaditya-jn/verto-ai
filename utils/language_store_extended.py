# utils/language_store_extended.py
import json
import os

PROFILES_FILE = os.getenv("USER_PROFILES_FILE", "user_profiles.json")


def _save(store: dict):
    with open(PROFILES_FILE, "w") as f:
        json.dump(store, f, indent=2)


def load_profiles() -> dict:
    if not os.path.exists(PROFILES_FILE):
        return {}
    with open(PROFILES_FILE) as f:
        return json.load(f)


def get_profile(phone_number: str) -> dict:
    return load_profiles().get(phone_number, {})


def save_profile(phone_number: str, language: str | None = None,
                 locality: str | None = None,
                 awaiting_locality: bool | None = None) -> dict:
    profiles = load_profiles()
    profile = profiles.get(phone_number, {})
    profile.setdefault("language", "English")
    profile.setdefault("locality", None)
    profile.setdefault("awaiting_locality", False)

    if language is not None:
        profile["language"] = language
    if locality is not None:
        profile["locality"] = locality.strip()
    if awaiting_locality is not None:
        profile["awaiting_locality"] = awaiting_locality

    profiles[phone_number] = profile
    _save(profiles)
    return profile


def get_users_by_locality(locality: str, exclude_phone: str | None = None) -> list[str]:
    target = (locality or "").strip().lower()
    if not target:
        return []

    users = []
    for phone_number, profile in load_profiles().items():
        if phone_number == exclude_phone:
            continue
        stored_locality = (profile.get("locality") or "").strip().lower()
        if stored_locality == target:
            users.append(phone_number)
    return users
