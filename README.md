# Disha AI - Malayalam voice agent for college admissions

Disha picks up phone calls to a college admission office and answers questions **in Malayalam, by voice**: seats, eligibility, quotas, placements, hostel, contact details. It answers only from the college's own data, remembers returning callers, and turns interested callers into consultation leads for the staff.

**Why it matters:** admission offices in Kerala get hundreds of repetitive calls in peak season, mostly in Malayalam, often outside office hours. Most voice bots work only in English or Hindi. Disha handles the common questions 24/7 in the caller's own language and passes real leads to humans.

## How a call flows

```
Caller (phone) -> Twilio media stream -> FastAPI websocket
  -> Silero VAD        detects when the caller stops speaking
  -> Faster-Whisper    Malayalam speech to text (Thennal whisper-medium-ml, int8, CPU)
  -> IndicTrans2       Malayalam to English
  -> Intent + RAG      intent detection + ChromaDB search over the college data
  -> Phi-4 Mini        answer in English (GGUF, llama.cpp, CPU) + guardrails
  -> IndicTrans2       English to Malayalam
  -> Piper TTS         Malayalam speech (local ml_IN-meera voice), Sarvam cloud TTS as fallback
  -> back to the caller
Every turn (text, intent, latency of each step) is logged to Supabase.
```

## What is special

- **Runs fully local on a CPU-only laptop.** Speech, translation, retrieval, LLM and TTS all run on the machine (no GPU, no paid LLM API). Only logging uses the cloud (Supabase).
- **Malayalam end to end** by routing through English: open models are much stronger in English, so the LLM reasons in English and IndicTrans2 handles both directions.
- **Grounded answers, no made-up facts.** RAG over the college's data plus guardrails: if the data has no answer, it says so instead of guessing.
- **Reflexes for speed.** Greetings and unclear audio play pre-recorded clips without calling the LLM; a "please wait" clip plays while the answer is generated.
- **Speech-friendly text.** Phone numbers, URLs, emails and acronyms (KEAM, NAAC, B.Tech) are rewritten into Malayalam phonetics before TTS so they are read out correctly.
- **Caller memory and lead capture.** After each call the LLM extracts name, course interest and marks; callers who accept a consultation become rows in `consultation_requests` for the admission team.
- **Resilient TTS.** Piper runs locally and free; if it cannot load, the server switches to Sarvam's streaming cloud TTS automatically.

## Project layout

| Folder / file | What it does |
|---|---|
| `backend/` | FastAPI server, Twilio websocket, VAD, STT worker, the per-call pipeline |
| `llm/` | Brain: intent, RAG (`llm/rag/`), prompt, Phi-4 engine, guardrails, translation |
| `translate/` | IndicTrans2 wrapper |
| `tts/` | Piper TTS (primary) and Sarvam TTS (fallback) |
| `db/` | Supabase logging, caller profiles, schema fix (`fix_schema.sql`) |
| `session/` | In-call conversation memory |
| `data/` | College knowledge base (source text for RAG) |
| `assets/` | Pre-recorded clips (welcome, wait, fallback) |
| `sim_call.py` | Test a full call without a phone: laptop mic and speakers, or a WAV file |

## Run it

Python 3.12 (the code needs `audioop`, removed in 3.13). Full step-by-step setup, model downloads and the Supabase schema are in [`HOW_TO_RUN.md`](HOW_TO_RUN.md).

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
# download models into models/ (HOW_TO_RUN.md step 3)
# create db/.env with SUPABASE_URL, SUPABASE_KEY, HF_TOKEN (SARVAM_API_KEY optional, for the fallback)
python -m llm.seed_brain           # build the knowledge base (rag_db/)
python -m backend.main_server      # terminal 1: start the server (port 5001)
python sim_call.py --mic           # terminal 2: talk to it in Malayalam
```

For a real phone call, expose port 5001 with ngrok and point a Twilio number's media stream to `wss://<host>/twilio/stream` (HOW_TO_RUN.md step 8).

## Status

- Tested end to end with simulated calls (`sim_call.py`): Malayalam voice in, spoken Malayalam answer out, every turn logged in Supabase.
- On a CPU-only laptop a reply takes about 40 s, mostly Phi-4 reading the prompt. Next step: run the LLM on the GPU (Vulkan build of llama.cpp) and shorten the retrieved context.
- The Twilio phone path is implemented; live phone testing is pending.
