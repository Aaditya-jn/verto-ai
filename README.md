<div align="center">

# 🛡️ Verto AI

### Multilingual agentic fact-checking for WhatsApp & Telegram

One FastAPI + MCP pipeline that verifies forwarded text, images, videos, and PDFs — claim decomposition,
live web corroboration, dead-link filtering, and bilingual verdicts in **English, Hindi, Marathi, and Gujarati**.
**Self-hosted. Open source (MIT).**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-DeepAgent-1C3C3C?logo=langchain&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-FastMCP%20%2B%20Tavily-6E56CF)
![Twilio](https://img.shields.io/badge/WhatsApp-Twilio%20API-F22F46?logo=twilio&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Quick start](#-quick-start) · [Demo & Web Portal](#-demo--web-portal) · [Channels](#-channels-whatsapp--telegram) · [Features](#-what-it-does) · [Architecture](#️-architecture) · [Deployment](#️-production-deployment-aws-lightsail) · [Engineering notes](#-engineering-challenges--lessons-learned)

</div>

> **Status: active prototype.** Verto AI is built end to end and deployed on AWS Lightsail for live WhatsApp and Telegram
> verification. It is an automated fact-checking assistant — not an authoritative source of truth — and always surfaces
> live-checked source links so users can verify primary reporting themselves.

---

## 🎬 Demo & Web Portal

| | Link / Handle | Notes |
|---|---|---|
| 🎥 **Demo Video** | [Watch on YouTube](https://www.youtube.com/watch?v=rgtEVu8cJOw&t=41s) | End-to-end walkthrough of multimodal fact-checking |
| 🌐 **Web Portal** | [verto-ai-frontend.vercel.app](https://verto-ai-frontend.vercel.app/) | Static landing page (`frontend/`) with QR codes & one-tap launch links |
| 💬 **WhatsApp** | `+1 (415) 523-8886` (`join equally-listen`) | Primary channel via Twilio Sandbox |
| ✈️ **Telegram** | [@vertoai_bot](https://t.me/vertoai_bot) | Instant bot access — no sandbox join step required |

---

## 🚀 Quick start

You need **Python 3.11+**, a [Twilio account](https://www.twilio.com/console) (and/or a Telegram Bot token from `@BotFather`),
a [Google AI Studio key](https://ai.google.dev/), and [ngrok](https://ngrok.com/) for local webhook testing.

```bash
git clone https://github.com/Aaditya-jn/verto-ai.git && cd verto-ai
python3.11 -m venv venv && source venv/bin/activate
pip install --upgrade pip && pip install -r requirements.txt
cp .env.example .env                    # fill in your Twilio, Telegram, and Gemini keys
uvicorn main:app --reload --port 8000   # starts FastAPI + persistent FastMCP stdio subprocess
```

In a second terminal, expose port `8000` with ngrok:

```bash
ngrok http 8000
```

| Endpoint | Method | Purpose |
|---|---|---|
| `/webhook` | `POST` | Twilio WhatsApp webhook (returns `200` immediately, processes in background) |
| `/telegram/webhook` | `POST` | Telegram Bot webhook (optional `X-Telegram-Bot-Api-Secret-Token` check) |
| `/test` | `POST` | Local testing endpoint for direct claim checks |

Set your Twilio WhatsApp Sandbox **"When a message comes in"** URL to `https://<YOUR_NGROK_URL>/webhook` (`HTTP POST`),
and/or register your Telegram webhook against `https://<YOUR_NGROK_URL>/telegram/webhook`.

---

## 💬 Channels (WhatsApp & Telegram)

Both messaging channels feed into the same shared `process_fact_check` pipeline, while handling platform-specific media
limits, typing indicators, and message formatting.

<table>
<tr><th>WhatsApp (Twilio Sandbox)</th><th>Telegram Bot</th></tr>
<tr><td>

- **Activate:** Send `join equally-listen` (or `hello`)
- **Select language:** Reply `1` (Hindi), `2` (Marathi), or `3` (Gujarati)
- **Fact-check:** Forward text, images, videos, or PDFs
- **Long replies:** Automatically split into `≤ 1,550`-char chunks to stay under Twilio's `1,600`-char limit

</td><td>

- **Activate:** Tap **Start** or send `hello` (no sandbox code needed)
- **Select language:** Reply `1` (Hindi), `2` (Marathi), or `3` (Gujarati)
- **Fact-check:** Forward text, images, videos, or PDFs (up to Telegram's `20 MB` bot limit)
- **UX:** Shows live `typing` indicator while downloading media and running the agent

</td></tr>
</table>

---

## ✨ What it does

| | |
|---|---|
| 🖼️ **Multimodal extraction** | Extracts claims from text, images (`JPEG`/`PNG`/`WebP` via Gemini Vision), videos (`MP4`/`3GP` via OpenCV frame sampling), and `PDF` documents (via PyMuPDF). |
| 🧩 **Multi-claim decomposition** | Automatically splits forwarded messages containing multiple distinct claims and verifies each claim independently. |
| 🕵️ **Agentic web verification** | Runs a **LangChain DeepAgent** wired to **Tavily MCP** (`tavily_search`, `tavily_research`) for real-time news corroboration. |
| 🔗 **Dead-link filtering** | Checks every cited URL concurrently with `httpx` (`HEAD` with `GET` fallback) before replying so users never receive 404 or hallucinated links. |
| ⚠️ **Domain-aware caution notes** | Classifies claims (`Political`, `Health`, `Communal`, `Celebrity`, `Sports`, `Disaster/Emergency`, `General`) and appends safety advisories for high-risk categories. |
| 🌐 **Multilingual verdicts** | Delivers structured verdicts (`REAL`, `FAKE`, `MISLEADING`) in English alongside **Hindi**, **Marathi**, or **Gujarati**. |
| ⚡ **Async webhook pipeline** | Acknowledges Twilio/Telegram webhooks immediately (`200 OK`) and processes the agent pipeline in the background to prevent duplicate webhook retries. |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U["WhatsApp / Telegram User"] -->|Text · Image · Video · PDF| API["Twilio / Telegram API"]
    API -->|POST webhook · immediate 200 OK| GW["FastAPI Server · main.py"]
    subgraph BG["Background Task · process_fact_check"]
      direction TB
      DA["LangChain DeepAgent · agent/deep_agent.py"]
      MCP["Local FastMCP (stdio) · mcp_server.py<br/>Gemini Vision · OpenCV · PyMuPDF · Translation"]
      TAV["Remote Tavily MCP (Streamable HTTP)<br/>Live Web Search & Deep Research"]
      DA <--> MCP
      DA <--> TAV
    end
    GW -->|asyncio.create_task| BG
    BG -->|Concurrent HEAD/GET check| URL["Live URL Filter · httpx"]
    URL -->|Chunked / Bilingual Reply| API
```

```text
verto_ai/
├── main.py                        # FastAPI webhooks (/webhook, /telegram/webhook, /test) & background pipeline
├── mcp_server.py                  # FastMCP stdio server (image, video, PDF, translation tools)
├── agent/
│   └── deep_agent.py              # LangChain DeepAgent & persistent MCP client lifecycle
├── handlers/
│   ├── sandbox_handler.py         # Activation & language selection logic
│   ├── media_handler.py           # Twilio media download & MIME categorization
│   ├── telegram_handler.py        # Telegram webhook parsing, media download & typing indicator
│   └── reply_formatter.py         # Structured verdict & multi-claim formatting
├── utils/
│   ├── language_store.py          # Per-user language preference store
│   ├── language_store_extended.py # Extended user profile store
│   ├── claim_tracker.py           # Repeated fake-claim tracking
│   └── logger.py                  # Structured activity logger
├── frontend/                      # Zero-build static portal (WhatsApp & Telegram QR + deep links)
│   ├── index.html
│   ├── styles.css
│   └── script.js
├── .env.example                   # Environment variable template
└── requirements.txt               # Python dependencies
```

### Configuration

| Variable | Needed | Purpose |
|---|---|---|
| `TWILIO_ACCOUNT_SID` · `TWILIO_AUTH_TOKEN` | for WhatsApp | Twilio API credentials |
| `TWILIO_WHATSAPP_FROM` | for WhatsApp | Twilio WhatsApp sender (e.g. `whatsapp:+14155238886`) |
| `TELEGRAM_BOT_TOKEN` | for Telegram | Bot token from `@BotFather` |
| `TELEGRAM_WEBHOOK_SECRET` | recommended | Secret verified against `X-Telegram-Bot-Api-Secret-Token` |
| `GOOGLE_API_KEY` | yes | Google Gemini API key |
| `SEARCH_API_KEY` | optional | Optional Google Search API key |
| `USER_LANG_FILE` | – | Path to language store JSON (default: `user_languages.json`) |
| `LOG_LEVEL` · `AGENT_VERBOSE` | – | `INFO`/`DEBUG` logging and verbose LangChain internals (`false` by default) |

---

## ☁️ Production Deployment (AWS Lightsail)

### Backend (`systemd` on Amazon Linux)

Verto AI runs as a persistent single-worker `systemd` service on **AWS Lightsail** so the `stdio` FastMCP child process and
lightweight JSON stores stay warm in memory:

```bash
# 1. Install system dependencies & Python 3.11
sudo yum update -y
sudo yum install -y python3.11 git glib2

# 2. Clone & install dependencies (--no-cache-dir keeps disk/RAM low on small instances)
git clone https://github.com/Aaditya-jn/verto-ai.git
cd verto-ai
python3.11 -m venv venv && source venv/bin/activate
pip install --no-cache-dir -r requirements.txt
```

Create `/etc/systemd/system/verto-ai.service`:

```ini
[Unit]
Description=Verto AI FastAPI WhatsApp & Telegram Webhook
After=network.target

[Service]
User=ec2-user
WorkingDirectory=/home/ec2-user/verto-ai
EnvironmentFile=/home/ec2-user/verto-ai/.env
ExecStart=/home/ec2-user/verto-ai/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable, start, and tail logs:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now verto-ai
sudo journalctl -u verto-ai -f
```

Routine updates:

```bash
cd ~/verto-ai && git pull origin main && sudo systemctl restart verto-ai
```

### Frontend (`frontend/`)

The landing page in [`frontend/`](frontend/index.html) is plain HTML, CSS, and vanilla JS (using `qrcodejs` via CDN) — no
build step required. Deploy the `frontend/` directory directly to **Vercel**, **Netlify**, or **GitHub Pages**, and
update `VERTO_CONFIG` in [`frontend/script.js`](frontend/script.js) with your WhatsApp sandbox number, join code, and
Telegram bot username.

---

## 🧱 Engineering Challenges & Lessons Learned

Real issues we hit while building and deploying Verto AI, and how we solved them:

- **Twilio 15-second webhook timeout & duplicate retries:** Multi-claim verification, web search, and translation routinely take 20–90 seconds, which caused Twilio to time out and re-deliver the same webhook. **Fix:** `/webhook` and `/telegram/webhook` now return `200 OK` immediately and run `process_fact_check` in an `asyncio.create_task` background worker.
- **WhatsApp's 1,600-character message limit:** Detailed bilingual verdicts with multiple claims and source links failed silently or errored when exceeding Twilio's limit. **Fix:** Added `_split_whatsapp_message` (`WHATSAPP_CHAR_LIMIT = 1550`) to chunk replies cleanly on paragraph, newline, or word boundaries.
- **Hallucinated or 404 URLs & Cloudflare `HEAD` blocks:** LLM-cited URLs occasionally 404'd or were blocked by `HEAD` requests on news sites. **Fix:** `filter_sources_alive` checks every cited URL concurrently via `httpx` (`HEAD` first, falling back to `GET` with a browser `User-Agent`) and strips dead links before sending.
- **MCP `stdio` subprocess failing inside `venv`:** Spawning `mcp_server.py` with bare `python` failed to find installed packages and env vars on Lightsail. **Fix:** Switched to `sys.executable` with inherited `os.environ` and kept a single persistent MCP session inside FastAPI `lifespan` (`--workers 1`).
- **Multi-claim & video processing timeouts:** Complex multi-claim messages and OpenCV video frame extraction hit early agent timeouts. **Fix:** Increased the agent execution timeout to `180s` with graceful fallback messages.
- **Small Lightsail instance memory/disk limits:** Standard `pip install` exhausted memory on small instances. **Fix:** Installed with `--no-cache-dir` and kept the runtime lean with JSON stores instead of a heavy database.

<details>
<summary><b>Edge cases handled in production</b> — click to expand</summary>

| Scenario | Behavior |
|---|---|
| Audio message | Replies that audio is not supported yet |
| Video > 16 MB (WhatsApp) / > 20 MB (Telegram) | Prompts user to send a shorter clip or screenshot |
| Agent timeout (`> 180s`) | Notifies user and suggests a shorter snippet |
| Media download failure | Prompts user to retry |
| Dead / 404 cited URLs | Filtered out; falls back to `"No verified source found."` |
| Non-JSON agent output | Falls back to raw agent response |

</details>

---

## 🤝 Contributing & License

Contributions are welcome via [GitHub Issues](https://github.com/Aaditya-jn/verto-ai/issues) and Pull Requests. See [CONTRIBUTING.md](CONTRIBUTING.md).  
Licensed under the **MIT License** — see [LICENSE](LICENSE).

> **Disclaimer:** Verto AI is an automated fact-checking assistant and should not be treated as an authoritative source of truth. Always cross-verify critical claims with trusted primary sources.
