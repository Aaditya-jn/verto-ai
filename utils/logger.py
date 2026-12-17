# utils/logger.py
import os
import logging

os.makedirs("logs", exist_ok=True)

APP_LOG_LEVEL = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)

# Keep third-party INFO chatter out of the terminal.
# Our own "__main__" logger is explicitly set back to APP_LOG_LEVEL below.
root_logger = logging.getLogger()
root_logger.setLevel(logging.WARNING)

# Avoid adding duplicate handlers if the logger is imported/loaded multiple times
if not root_logger.handlers:
    # File handler keeps debug details for troubleshooting
    file_handler = logging.FileHandler("logs/activity.log")
    file_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    file_handler.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)

    # Console/Terminal handler with exactly the requested format
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s: %(message)s"))
    console_handler.setLevel(APP_LOG_LEVEL)
    root_logger.addHandler(console_handler)

# Quiet noisy third-party loggers (HTTP dumps, MCP protocol chatter, etc.)
for _name in (
    "httpx",
    "httpcore",
    "urllib3",
    "twilio.http_client",
    "mcp",
    "fastmcp",
    "google_genai",
    "google.generativeai",
    "watchfiles",
    "watchfiles.main",
    "langchain",
    "langchain_core",
    "langchain_classic",
    "langgraph",
):
    logging.getLogger(_name).setLevel(logging.WARNING)

# This module repeats "Key 'additionalProperties' is not supported in schema"
# for every tool schema. It is harmless but very noisy.
logging.getLogger("langchain_google_genai._function_utils").setLevel(logging.ERROR)

# Our own webhook logs already report incoming requests.
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

# Export standard logger
logger = logging.getLogger("__main__")
logger.setLevel(APP_LOG_LEVEL)

def log(event: str, phone: str, data: str = ""):
    logger.info(f"[{phone}] {event} | {data[:200]}")
