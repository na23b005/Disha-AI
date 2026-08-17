# Disha AI – Voice Backend

**Disha AI** is a real-time, phone-based AI admission assistant for a college in Kerala. It handles inbound calls via Twilio, processes Malayalam speech, understands intent, fetches relevant context from a RAG database, generates a response using an LLM, and replies in Malayalam — all in a few seconds.

---

## Pipeline Overview

```
Twilio (Phone Call)
      │
      ▼
  Mu-law Audio (8kHz)
      │  upsample → 16kHz
      ▼
  VAD (Silero ONNX)          ← detects when the user has finished speaking
      │
      ▼
  STT (faster-whisper)       ← transcribes Malayalam speech to text
      │
      ▼
  Translation (IndicTrans2)  ← Malayalam → English
      │
      ▼
  Intent Detection           ← classifies query (fee / seat / placement / general …)
      │
      ▼
  RAG Retrieval (ChromaDB)   ← fetches relevant college related facts
      │
      ▼
  LLM (Phi-4-mini GGUF)     ← generates English response
      │
      ▼
  Guardrails                 ← safety & hallucination check
      │
      ▼
  Translation (IndicTrans2)  ← English → Malayalam
      │
      ▼
  TTS (Sarvam Cloud / Piper) ← text → speech
      │
      ▼
  Twilio (Mu-law 8kHz)       ← streamed back to the caller
```

---

## Project Structure

```
disha_ai_backend/
├── backend/
│   ├── main_server.py        # Entry point — starts Uvicorn on :5001
│   ├── twilio_server.py      # FastAPI app + Twilio WebSocket handler
│   ├── call_pipeline.py      # Orchestrates STT → LLM → TTS per turn
│   ├── call_context.py       # Per-call state (call_id, phone, stream SID)
│   ├── stt_worker.py         # faster-whisper Malayalam ASR
│   └── vad_stream.py         # Silero VAD — end-of-speech detection
│
├── llm/
│   ├── brain.py              # Main LLM orchestrator (translate + intent + RAG + generate)
│   ├── engine.py             # llama-cpp-python wrapper for Phi-4-mini GGUF
│   ├── intent.py             # Zero-shot intent classifier
│   ├── prompt.py             # System prompt builder
│   ├── guardrails.py         # Post-generation safety filter
│   ├── scheduler.py          # GPU / CPU async task scheduler
│   ├── translate.py          # IndicTrans2 ml↔en helpers
│   ├── cache.py              # Response caching
│   ├── rag_check.py          # RAG relevance checker
│   ├── seed_brain.py         # Seeds initial RAG knowledge base
│   └── rag/
│       ├── embedder.py       # sentence-transformers embedder
│       └── retriever.py      # ChromaDB retriever
│
├── tts/
│   └── tts_module.py         # SarvamTTS (cloud) + TTSModule (local Piper)
│
├── db/
│   ├── client.py             # Supabase client initializer
│   ├── call_repo.py          # Call session CRUD
│   ├── ai_repo.py            # Processing step + intent logging
│   └── snapshot_repo.py      # Per-caller snapshot (name, interest, marks)
│
├── session/
│   └── session_store.py      # In-memory conversation history store
│
├── translate/                # IndicTransToolkit integration helpers
├── assets/                   # Pre-loaded WAV reflexes (welcome, wait1-N, fallback)
├── data/                     # Source documents for RAG ingestion
├── models/                   # Downloaded model weights (see below)
├── scripts/
│   └── fake_twilio.py        # Local test harness — simulates Twilio WebSocket
│
├── download_models.py        # One-shot model downloader
├── requirements.txt
└── supabase_setup.sql        # Database schema (run once in Supabase SQL Editor)
```

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.10+ | Tested on 3.10 / 3.11 |
| PyTorch | CPU or CUDA — install separately before `requirements.txt` |
| IndicTransToolkit | Must be installed from source (see below) |
| Supabase account | Free tier is sufficient |
| Sarvam AI API key | For cloud TTS — or switch to local Piper |
| Twilio account | Phone number + ngrok or a public URL |

---

## Setup

### 1. Clone & create a virtual environment

```bash
git clone <repo-url>
cd disha_ai_backend

python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 2. Install IndicTransToolkit (from source — must be first)

```bash
pip install git+https://github.com/AI4Bharat/IndicTransToolkit.git
```

### 3. Install remaining dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create `db/.env`:

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
HF_TOKEN=hf_...          # Optional — only needed for gated HuggingFace models
```

### 5. Set up the Supabase database

Open your Supabase project → **SQL Editor** → paste and run `supabase_setup.sql`.

This creates 7 tables:

| Table | Purpose |
|---|---|
| `caller_profiles` | One row per unique caller phone number |
| `call_sessions` | One row per inbound call |
| `call_messages` | Full transcript — every user & AI utterance |
| `ai_processing_steps` | Per-step latency trace (STT / LLM / TTS / translate) |
| `intent_logs` | What the caller asked about each turn |
| `interest_signals` | High-intent callers flagged for follow-up |
| `consultation_requests` | Callers who agreed to a callback (name + PCM marks) |

### 6. Download AI models

```bash
python download_models.py
```

This downloads (~10 GB total):

| Model | Location | Approx. Size |
|---|---|---|
| faster-whisper-small (STT) | `models/whisper/` | ~245 MB |
| Phi-4-mini-instruct Q5_K_M (LLM) | `models/llm/Phi-4-mini-instruct-Q5_K_M.gguf` | ~3.8 GB |
| Silero VAD ONNX | `models/silero_vad.onnx` | ~2 MB |
| IndicTrans2 ml→en (1B) | `models/indictrans2/` | ~4 GB |
| IndicTrans2 en→ml (1B) | `models/en-indictrans2/` | ~4 GB |

### 7. Seed the RAG knowledge base

Place source documents (PDFs / text files) in `data/`, then run:

```bash
python llm/seed_brain.py
```

This embeds and stores college admission data (fees, seats, placements, programs) in ChromaDB under `rag_db/`.

### 8. Add audio assets

Place the following WAV files in `assets/` (**16 kHz, mono, PCM**):

| File | When played |
|---|---|
| `welcome.wav` | Played immediately when a call connects |
| `wait1.wav`, `wait2.wav`, … | Random filler while LLM is processing |
| `fallback.wav` | When RAG returns no results |
| `intro.wav` | Reflex for greetings (hello, hi, …) |

---

## Running the Server

```bash
python backend/main_server.py
```

The server starts on **port 5001**.

### Expose via ngrok (required for Twilio)

```bash
ngrok http 5001
```

Copy the `https://xxxx.ngrok-free.app` URL.

### Configure Twilio

In your Twilio phone number settings, set the **Voice Webhook (HTTP POST)** to:

```
https://xxxx.ngrok-free.app/voice
```

Twilio POSTs to `/voice` when a call arrives. The server returns TwiML that opens a `<Stream>` WebSocket to `/twilio/stream`, where the real-time audio pipeline runs.

---

## TTS Modes

Switch between cloud and local TTS by editing `backend/twilio_server.py`:

```python
tts_mode = "sarvam"   # "sarvam" for cloud | "piper" for local
```

| Mode | Provider | Notes |
|---|---|---|
| `sarvam` | Sarvam AI (cloud) | Best Malayalam quality; requires API key |
| `piper` | Local ONNX | Fully offline; lower latency on CPU |

---

## Local Testing (without Twilio)

Use the fake Twilio simulator to test the full pipeline locally with a WAV file:

```bash
python scripts/fake_twilio.py
```

This streams audio into the WebSocket and prints the AI's responses, with no real phone call or Twilio account required.

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| **Walkie-talkie lock** | A per-call `asyncio.Lock` prevents concurrent LLM invocations — only one turn at a time |
| **Smart filler audio** | If the query is >15 chars, a random `waitN.wav` plays while the LLM generates, masking latency |
| **Reflex responses** | Common greetings bypass the full pipeline and stream a pre-loaded WAV instantly |
| **Hybrid VAD trigger** | Combines Silero AI probability *and* raw energy threshold to handle 8kHz→16kHz upsampling artefacts from Twilio |
| **Post-call memory extraction** | After hangup, a background LLM pass extracts the caller's name, course interest, PCM marks, and consultation intent and persists them to Supabase |
| **Dictionary patch** | Hardcoded corrections for common STT/translation mishearings specific to the college (e.g., "dispute" → "TIST college") |
| **Asset pre-loading** | All WAV files in `assets/` are read into RAM on startup (header stripped) so playback has zero disk I/O |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/voice` | Twilio voice webhook — returns TwiML `<Stream>` |
| `WS` | `/twilio/stream` | Real-time bidirectional audio WebSocket |
| `GET` | `/app` | Serves the web client (`web_client/index.html`) |

---

## Environment Variables Reference

| Variable | File | Description |
|---|---|---|
| `SUPABASE_URL` | `db/.env` | Your Supabase project URL |
| `SUPABASE_KEY` | `db/.env` | Supabase service role (anon) key |
| `HF_TOKEN` | `db/.env` | HuggingFace token (optional, for gated models) |

> **Note:** The Sarvam TTS API key is currently hardcoded in `backend/twilio_server.py`. Move it to `db/.env` before deploying to production.
