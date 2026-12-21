# handlers/sandbox_handler.py

ACTIVATION_KEYWORDS = ["join", "hello", "hi", "start", "/start", "hey", "helo", "नमस्ते", "namaste"]

ACTIVATION_REPLY = """Verto AI Sandbox: ✅ You are all set! The sandbox can now send/receive messages from whatsapp:+14155238886. Reply stop to leave the sandbox any time.

Additionally the default language for conversation is English 
Here are the currently supported languages you can choose from these:

1. Hindi
2. Marathi
3. Gujarati
4. English (Default)

Reply with 1, 2, 3, or 4 (or the language name) to switch your language anytime. Otherwise, just send any news to fact-check! 🔍"""

TELEGRAM_ACTIVATION_REPLY = """🛡️ Welcome to Verto AI!

Send any news headline, image, short video, or PDF document and I will fact-check it for you.

The default language is English. You can also choose a regional language:

1. Hindi
2. Marathi
3. Gujarati
4. English (Default)

Reply with 1, 2, 3, or 4 (or the language name) to switch your language anytime. Otherwise, just send any news to fact-check! 🔍"""

LANGUAGE_MAP = {
    "0": "English",
    "1": "Hindi",
    "2": "Marathi",
    "3": "Gujarati",
    "4": "English",
    "en": "English",
    "english": "English",
    "hindi": "Hindi",
    "marathi": "Marathi",
    "gujarati": "Gujarati",
}

LANGUAGE_CONFIRMED = {
    "English": "✅ Language set to English. Send any news to fact-check! 🔍",
    "Hindi": "✅ भाषा हिंदी में सेट की गई। अब कोई भी खबर भेजें, हम जाँच करेंगे! 🔍",
    "Marathi": "✅ भाषा मराठीमध्ये सेट केली. आता कोणतीही बातमी पाठवा, आम्ही तपासू! 🔍",
    "Gujarati": "✅ ભાષા ગુજરાતીમાં સેટ કરી. હવે કોઈ પણ સમાચાર મોકલો, અમે તપાસ કરીશું! 🔍",
}

LOCALITY_PROMPT = """📍 Which city/area are you in?

Reply with your city or area name (e.g., Indore, Mumbai, Pune)."""

LOCALITY_CONFIRMED = "✅ Locality saved: {locality}. Now send any news to fact-check! 🔍"


def is_activation_message(text: str) -> bool:
    text_lower = text.lower().strip()
    if len(text.strip()) > 40:
        return False
    return any(kw in text_lower for kw in ACTIVATION_KEYWORDS)


def is_language_selection(text: str) -> str | None:
    return LANGUAGE_MAP.get(text.strip().lower())
