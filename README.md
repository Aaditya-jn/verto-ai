# 🛡️ Verto AI — Multilingual WhatsApp Fake News Detector

Verto AI is an agentic, multimodal fact-checking system delivered over **WhatsApp (Twilio)**. Users can forward text claims, images, short videos, or PDF documents to receive structured fact-check verdicts (`REAL`, `FAKE`, or `MISLEADING`) with live-verified source links in English and regional Indian languages (**Hindi**, **Marathi**, and **Gujarati**).

---

## ✨ Key Capabilities

- **Multimodal Claim Extraction:** Extracts news claims from text, images (`JPEG`/`PNG`/`WebP`), videos (`MP4`/`3GP` via OpenCV frame sampling), and `PDF` documents (via PyMuPDF).
- **Multi-Claim Decomposition:** Automatically splits forwarded messages containing multiple distinct claims and verifies each independently.
- **Agentic Web Verification:** Uses a **LangChain DeepAgent** connected to **Tavily MCP** (`tavily_search`, `tavily_research`) for real-time news corroboration.
- **Dead-Link Filtering:** Verifies all cited URLs concurrently via `httpx` before sending replies so users never receive 404 or fabricated links.
- **Domain-Aware Caution Notes:** Classifies claims (`Political`, `Health`, `Communal`, `Celebrity`, `Sports`, `Disaster/Emergency`, `General`) and appends safety advisories for high-risk categories.
- **Multilingual Output:** Sends verdicts in English alongside the user's selected regional language (`Hindi`, `Marathi`, or `Gujarati`).

---

## 🏗️ Architecture

```text
WhatsApp User
      │
      ▼
Twilio WhatsApp API ──(POST /webhook)──▶ FastAPI Server (main.py)
                                               │
                                               ├──▶ LangChain DeepAgent (agent/deep_agent.py)
                                               │         ├──▶ Local FastMCP via stdio (mcp_server.py)
                                               │         │      └─ Gemini Vision, OpenCV, PyMuPDF, Translation
                                               │         └──▶ Remote Tavily MCP via Streamable HTTP
                                               │                └─ Live Web Search & Deep Research
                                               │
                                               └──▶ Live URL Health Check (httpx) ──▶ Twilio Reply
```

- **MCP-First Tooling:** Media extraction and translation tools live inside `mcp_server.py` (`fastmcp`) and are spawned as a persistent `stdio` child process during FastAPI `lifespan` startup.
- **Single-Worker Design:** Persistent MCP sessions and lightweight JSON stores (`user_languages.json`) run cleanly under a single Uvicorn worker (`--workers 1`).

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **API & Webhook** | FastAPI, Uvicorn, HTTPX |
| **Messaging** | Twilio WhatsApp API |
| **AI & Orchestration** | LangChain DeepAgent, Google Gemini (`google-genai`, `langchain-google-genai`) |
| **Tooling & Search** | FastMCP (`stdio`), `langchain-mcp-adapters`, Tavily MCP (`streamable_http`) |
| **Media Processing** | OpenCV (`opencv-python-headless`), PyMuPDF (`fitz`), Pillow |

---

## 📁 Project Structure

```text
verto_ai/
├── main.py                        # FastAPI webhook (/webhook, /test) & reply pipeline
├── mcp_server.py                  # FastMCP server (image, video, PDF, translation tools)
├── agent/
│   └── deep_agent.py              # LangChain DeepAgent & persistent MCP client lifecycle
├── handlers/
│   ├── sandbox_handler.py         # Activation & language selection logic
│   ├── media_handler.py           # Twilio media download & MIME categorization
│   └── reply_formatter.py         # Structured WhatsApp verdict formatting
├── utils/
│   ├── language_store.py          # Per-user language preference store
│   ├── language_store_extended.py # Extended user profile store
│   ├── claim_tracker.py           # Repeated fake-claim tracking
│   └── logger.py                  # Structured activity logger
├── logs/
│   └── activity.log               # Runtime activity log
├── .env.example                   # Environment variable template
├── requirements.txt               # Python dependencies
└── README.md
```

---

## ⚙️ Environment Variables

Copy `.env.example` to `.env` and configure the following keys (never commit `.env`):

| Variable | Description |
|---|---|
| `TWILIO_ACCOUNT_SID` | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token |
| `TWILIO_WHATSAPP_FROM` | Twilio WhatsApp sender (e.g., `whatsapp:+14155238886`) |
| `GOOGLE_API_KEY` | Google Gemini API key |
| `USER_LANG_FILE` | Path to language store JSON (default: `user_languages.json`) |
| `AGENT_VERBOSE` | Optional (`true`/`false`) for verbose LangChain debug logs |

---

## 🚀 Local Development

**Prerequisites:** Python 3.11+, [Twilio Account](https://www.twilio.com/console), [Google AI Studio Key](https://ai.google.dev/), and [ngrok](https://ngrok.com/).

```bash
# 1. Clone the repository
git clone https://github.com/Aaditya-jn/verto-ai.git
cd verto-ai

# 2. Create and activate virtual environment
python3.11 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env with your API keys

# 5. Start the FastAPI server
uvicorn main:app --reload --port 8000
```

In a separate terminal, expose port `8000` with ngrok:

```bash
ngrok http 8000
```

Set your Twilio WhatsApp Sandbox **"When a message comes in"** webhook to `https://<YOUR_NGROK_URL>/webhook` (**HTTP POST**).

---

## ☁️ Production Deployment (AWS Lightsail + `systemd`)

Verto AI runs as a persistent `systemd` service on **AWS Lightsail (Amazon Linux)** with Git-based deployments:

```bash
# 1. Install system dependencies & Python 3.11
sudo yum update -y
sudo yum install -y python3.11 git glib2

# 2. Clone & install dependencies (no-cache for small instances)
git clone https://github.com/Aaditya-jn/verto-ai.git
cd verto-ai
python3.11 -m venv venv
source venv/bin/activate
pip install --no-cache-dir -r requirements.txt
```

Create `/etc/systemd/system/verto-ai.service`:

```ini
[Unit]
Description=Verto AI FastAPI WhatsApp Webhook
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

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now verto-ai
sudo journalctl -u verto-ai -f
```

For routine updates:

```bash
cd ~/verto-ai && git pull origin main && sudo systemctl restart verto-ai
```

---

## 💬 Usage & Edge Case Handling

### WhatsApp Commands
- **`join <keyword>`** or **`hello`** → Activates the bot and lists supported languages
- **`1`** / **`2`** / **`3`** → Sets output language to **Hindi**, **Marathi**, or **Gujarati**
- **Text / Image / Video / PDF** → Returns a structured fact-check verdict with verified sources

### Edge Cases

| Scenario | Behavior |
|---|---|
| Audio message | Replies that audio is not supported yet |
| Video > 16 MB | Prompts user to send a shorter clip or screenshot |
| Agent timeout (> 180s) | Notifies user and suggests a shorter snippet |
| Media download failure | Prompts user to retry |
| Dead/404 cited URLs | Filtered out; falls back to `"No verified source found."` |
| Non-JSON agent output | Falls back to raw agent response |

---

## 🤝 Contributing & License

Contributions are welcome via [GitHub Issues](https://github.com/Aaditya-jn/verto-ai/issues) and Pull Requests.  
Licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

> **Disclaimer:** Verto AI is an automated fact-checking assistant and should not be treated as an authoritative source of truth. Always cross-verify critical claims with trusted primary sources.
