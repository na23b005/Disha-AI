# How to run Disha AI

Run every command from the project root in PowerShell (Windows, CPU only). The code uses relative paths (`models/`, `assets/`, `rag_db/`), so it only works from the project root. First-time setup is steps 1-6 below; after that, use "Talk to it yourself".

## Talk to it yourself (laptop mic + speakers, no Twilio)

1. **Terminal 1** (server):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   python -m backend.main_server
   ```
   Wait about 40 s until it prints `AI Models Ready!` and `Application startup complete`.
2. **Terminal 2** (your "phone"):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   python sim_call.py --mic
   ```
3. You hear the welcome message. When terminal 2 shows `>> listening, speak now`, ask one question in Malayalam, clearly, then stop talking. About 0.8 s of silence ends your turn.
4. You hear a short "please wait" clip, then the answer after about 40 s (the first question takes about 15 s longer while the translator loads). Terminal 1 shows each step: what Whisper heard, the English translation, the intent, the LLM answer.
5. Ask the next question when it shows `>> listening` again. Press **Enter** in terminal 2 to hang up, and **Ctrl+C** in terminal 1 to stop the server.

Notes:
- While the assistant is talking, the mic is muted (terminal 2 shows `(assistant speaking, mic muted)`), so it does not hear itself from the speakers. Speak only when it says `listening`.
- If nothing happens after you speak, check Windows Settings -> Privacy & security -> Microphone -> "Let desktop apps access your microphone".
- Uses the default mic and speakers. Earphones work too.
- To test without speaking: `python sim_call.py <question.wav> reply.wav` streams a WAV file and saves everything the caller would hear.

## Sample questions and correct answers

Correct answers come from `data/toch.txt` (the curated college facts). The assistant answers in 1-2 Malayalam sentences, so it may give only part of a long answer.

| # | Ask (Malayalam) | Meaning | Correct answer |
|---|---|---|---|
| 1 | കമ്പ്യൂട്ടർ സയൻസിന് എത്ര സീറ്റുണ്ട്? | How many seats for Computer Science? | 180 seats (B.Tech CSE) |
| 2 | ഏതൊക്കെ ബ്രാഞ്ചുകളാണ് ഉള്ളത്? | Which branches are there? | CSE, ECE, Mechanical, Civil, Safety & Fire, IT, EEE, Robotics & Automation, Electrical & Computer |
| 3 | ബി.ടെക്കിന് ചേരാൻ എത്ര മാർക്ക് വേണം? | Marks needed to join B.Tech? | 45% in Physics, Chemistry and Maths in Class 12 |
| 4 | മാനേജ്മെന്റ് ക്വാട്ടയിൽ അഡ്മിഷൻ എങ്ങനെയാണ്? | How does management quota admission work? | 35% of seats, given by the institute on Class 12 PCM (min 45%) plus a valid KEAM or JEE score |
| 5 | എൻആർഐ ക്വാട്ടയ്ക്ക് കീം നിർബന്ധമാണോ? | Is KEAM required for NRI quota? | No. NRI quota (15% of seats) uses Class 12 PCM marks (min 45%); KEAM/JEE not mandatory |
| 6 | അഡ്മിഷന് വിളിക്കേണ്ട ഫോൺ നമ്പർ ഏതാണ്? | Phone number for admissions? | +91 9995043464 |
| 7 | കോളേജിന്റെ പ്രിൻസിപ്പൽ ആരാണ്? | Who is the principal? | Prof. (Dr.) Preethi Thekkath |
| 8 | പ്ലേസ്മെന്റിന് ഏതൊക്കെ കമ്പനികൾ വരാറുണ്ട്? | Which companies come for placements? | Infosys (57 offers), UST (17), Cognizant (14), Rialto (14), Sharda Motor (11), also IBM, Accenture, Wipro; 90%+ placed, 360+ offers |
| 9 | ഹോസ്റ്റൽ സൗകര്യം ഉണ്ടോ? | Is there a hostel? | Yes, separate in-campus hostels for boys and girls, 700 students in total |
| 10 | എം.ബി.എ കോഴ്സ് എത്ര വർഷമാണ്? | How long is the MBA? | 2 years full-time; Finance, Marketing, HR, Operations |
| 11 | ലാറ്ററൽ എൻട്രിയിൽ കമ്പ്യൂട്ടർ സയൻസിന് എത്ര സീറ്റുണ്ട്? | Lateral entry seats for CSE? | 18 |
| 12 | കോളേജ് എവിടെയാണ്? | Where is the college? | Arakkunnam, Ernakulam, Kerala 682313 |
| 13 | ബി.ടെക്കിന്റെ ഫീസ് എത്രയാണ്? | What is the B.Tech fee? | No amount in the data (fees follow Kerala Government orders), so it should say it doesn't have the detail |
| 14 | ഹലോ | Hello | Plays the recorded intro clip (no LLM) |

Consultation flow (ask in order): "എനിക്ക് അഡ്മിഷൻ വേണം" (I want admission) -> it offers a consultation; "അതെ" (yes) -> it asks your name and Class 12 PCM marks; "എന്റെ പേര് അരുൺ, എനിക്ക് 85 ശതമാനം മാർക്കുണ്ട്" -> it thanks you. After you hang up, a row appears in Supabase `consultation_requests`.

Pipeline: phone call (Twilio) -> VAD (Silero) -> STT (Faster-Whisper, Thennal) -> Malayalam to English (IndicTrans2) -> intent + RAG (ChromaDB) -> Phi-4 Mini (llama.cpp) -> English to Malayalam -> TTS (Piper local, Sarvam cloud as fallback) -> back to the caller. Every turn is logged to Supabase.

## 1. One-time installs and accounts

| What | Why |
|---|---|
| Visual Studio 2022 Build Tools, "Desktop development with C++" workload | `llama-cpp-python` and `IndicTransToolkit` compile from source on Windows |
| Hugging Face account + read token. Click "Agree" on `ai4bharat/indictrans2-indic-en-dist-200M` and `ai4bharat/indictrans2-en-indic-dist-200M` | The translation models are gated |
| Supabase free project | The code writes every turn to Supabase and crashes without it |
| Sarvam API key (optional) | Only used if the local Piper TTS fails to load, and by `test_tts.py` to record the clips in `assets/` |
| Twilio trial + ngrok (free) | Only for the real phone call in step 8 |

## 2. Python environment

Use Python 3.12 (3.13 removed `audioop`, which the code needs).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -U pip wheel setuptools

pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install fastapi uvicorn python-dotenv python-multipart supabase numpy transformers sentence-transformers sentencepiece faster-whisper chromadb PyPDF2 python-docx langchain-text-splitters sounddevice websockets onnxruntime "piper-tts>=1.3" "huggingface_hub[cli]"
pip install IndicTransToolkit
pip install llama-cpp-python          # compiles, takes 10-15 min
pip install "transformers<5" "sentence-transformers<6"   # IndicTransToolkit breaks on transformers 5
pip check                             # should say "No broken requirements found."
```

## 3. Download the models (about 6 GB final)

The Hugging Face download cache goes to `C:\hf_cache`; delete it at the end.

```powershell
$env:HF_HOME = "C:\hf_cache"
$env:HF_TOKEN = "<your token, also in db\.env>"
mkdir models

# Phi-4 Mini (file name must match llm/brain.py:109)
hf download unsloth/Phi-4-mini-instruct-GGUF Phi-4-mini-instruct-Q5_K_M.gguf --local-dir models\llm

# IndicTrans2, both directions (skip the duplicate .bin weights)
hf download ai4bharat/indictrans2-indic-en-dist-200M --local-dir models\indictrans2 --exclude "pytorch_model.bin"
hf download ai4bharat/indictrans2-en-indic-dist-200M --local-dir models\en-indictrans2 --exclude "pytorch_model.bin"

# Whisper (Thennal Malayalam): download, convert to int8, add tokenizer.json
$snap = hf download thennal/whisper-medium-ml --exclude "training_args.bin"
ct2-transformers-converter --model $snap --output_dir models\whisper --quantization int8 --copy_files preprocessor_config.json
python -c "from transformers import WhisperTokenizerFast; WhisperTokenizerFast.from_pretrained(r'$snap').backend_tokenizer.save('models/whisper/tokenizer.json')"

# Silero VAD v5
Invoke-WebRequest https://github.com/snakers4/silero-vad/raw/v5.1.2/src/silero_vad/data/silero_vad.onnx -OutFile models\silero_vad.onnx

# Piper TTS, Malayalam voice (file name must match tts/tts_module.py)
hf download rhasspy/piper-voices ml/ml_IN/meera/medium/ml_IN-meera-medium.onnx ml/ml_IN/meera/medium/ml_IN-meera-medium.onnx.json --local-dir C:\hf_cache\piper
mkdir models\tts; copy C:\hf_cache\piper\ml\ml_IN\meera\medium\* models\tts\
```

If you used a different Thennal checkpoint (for example the small one), convert that one instead.

## 4. Supabase

1. Supabase -> Project Settings -> API. Copy the Project URL and the `service_role` key.
2. Create `db\.env`:
   ```
   SUPABASE_URL=https://YOUR-PROJECT.supabase.co
   SUPABASE_KEY=YOUR_SERVICE_ROLE_KEY
   ```
3. In the SQL Editor, run this schema (worked out from what the code writes). If the project already has the tables with older names (`input_data`, `intent_logs`), run `db\fix_schema.sql` instead; that is what was done for this project.

```sql
create table caller_profiles (
  id uuid primary key default gen_random_uuid(),
  phone_hash text unique not null, name text,
  total_calls int not null default 0,
  last_seen timestamptz default now(), created_at timestamptz default now());

create table call_sessions (
  id uuid primary key default gen_random_uuid(),
  freeswitch_uuid text, phone_hash text, status text, handled_by text,
  language_detected text, stt_quality text,
  started_at timestamptz default now(), ended_at timestamptz);

create table call_messages (
  id bigint generated always as identity primary key,
  call_id uuid references call_sessions(id) on delete cascade,
  speaker text, raw_text text, normalized_text text, confidence real,
  created_at timestamptz default now());

create table ai_processing_steps (
  id bigint generated always as identity primary key,
  call_id uuid references call_sessions(id) on delete cascade,
  step_type text, input jsonb, output jsonb, status text, latency_ms int,
  created_at timestamptz default now());

create table call_intents (
  id bigint generated always as identity primary key,
  call_id uuid references call_sessions(id) on delete cascade,
  intent text, confidence real, created_at timestamptz default now());

create table interest_signals (
  id bigint generated always as identity primary key,
  call_id uuid references call_sessions(id) on delete cascade,
  caller_id uuid references caller_profiles(id),
  quota_type text, strength text, created_at timestamptz default now());

create table consultation_requests (
  id bigint generated always as identity primary key,
  call_id uuid references call_sessions(id) on delete cascade,
  caller_phone text, caller_name text, pcm_marks text,
  status text default 'pending', created_at timestamptz default now());

create table admission_baseline (
  id bigint generated always as identity primary key,
  quota_type text, estimated_range text, confidence_level text,
  date date default current_date);
```

## 5. Keys

- All keys live in `db\.env` (git-ignored): `HF_TOKEN`, `SUPABASE_URL`, `SUPABASE_KEY`, and optionally `SARVAM_API_KEY`. No keys are in the code.
- Whisper runs on CPU with int8 (`backend/stt_worker.py`).

Do not run `test_tts.py` unless you want new clips: it overwrites everything in `assets/`.

## 6. Build the knowledge base

```powershell
python -m llm.seed_brain     # creates rag_db/
python -m llm.rag_check      # should print "Brain is healthy" and a test chunk
```

## 7. Test each part before a phone call

Speech-to-text (`welcome.wav` is Malayalam speech):
```powershell
python -c "import asyncio,wave; from backend.stt_worker import MalayalamSTT; s=MalayalamSTT('models/whisper'); w=wave.open('assets/welcome.wav'); print(asyncio.run(s.transcribe(w.readframes(w.getnframes()))))"
```

Translation:
```powershell
python -c "from llm.translate import ml_to_en,en_to_ml; print(ml_to_en('കമ്പ്യൂട്ടർ സയൻസിന് എത്ര സീറ്റുണ്ട്?')); print(en_to_ml('The B.Tech course is four years long.'))"
```

Brain (RAG + Phi-4 + Supabase). Save as `smoke_brain.py` in the project root, then `python smoke_brain.py`:
```python
import asyncio
from db.call_repo import start_call
from llm.brain import handle_llm

async def main():
    phone = "+910000000000"
    call_id, caller_id = start_call("local-test", phone)
    for q in ["കമ്പ്യൂട്ടർ സയൻസിന് എത്ര സീറ്റുണ്ട്?", "മാനേജ്മെന്റ് ക്വാട്ടയ്ക്ക് യോഗ്യത എന്താണ്?"]:
        print(await handle_llm(call_id, caller_id, phone, q))

asyncio.run(main())
```
Expected: `('text', '<Malayalam answer>', ...)` and new rows in the Supabase tables.

Full call without Twilio: see "Talk to it yourself" at the top (`python sim_call.py --mic`, or `python sim_call.py <caller.wav> reply.wav` for a recorded question).

## 8. Real phone call

1. Terminal 1: `python -m backend.main_server`. Wait for `AI Models Ready!` (allow Python through the firewall if asked).
2. Terminal 2: `ngrok http 5001`. Copy the `xxxx.ngrok-free.app` host.
3. Twilio -> create a TwiML Bin:
   ```xml
   <Response>
     <Connect>
       <Stream url="wss://xxxx.ngrok-free.app/twilio/stream">
         <Parameter name="caller" value="{{From}}"/>
       </Stream>
     </Connect>
   </Response>
   ```
4. Phone Numbers -> your trial number -> "A call comes in" -> pick that TwiML Bin.
5. Trial accounts: verify your mobile under Verified Caller IDs, then call the Twilio number (international rates to a US number).
6. You should hear the welcome clip. Ask a question in Malayalam; Terminal 1 logs VAD -> STT -> translation -> intent -> RAG -> LLM -> TTS.

## What to expect

- Slow on CPU: first turn 15-30 s (IndicTrans2 loads on first use), later turns about 6-12 s.
- About 7 GB RAM in use, so close Chrome.
- After step 3 works, delete `C:\hf_cache` to get the space back.

| Symptom | Fix |
|---|---|
| CUDA / `cudaErrorNoDevice` at startup | Whisper must run on CPU: check `device="cpu"` in `backend/stt_worker.py` |
| `Missing SUPABASE_URL` | `.env` must be inside the `db\` folder |
| `relation "..." does not exist` | Schema SQL from step 4 not run |
| `IndicTransToolkit` build error | Install Build Tools, then `pip install --no-cache-dir IndicTransToolkit` |
| llama `unknown model architecture` | `pip install -U llama-cpp-python` |
| `Could not find the 'input' column` / `call_intents` / `admission_baseline` | Existing tables don't match the code: run `db\fix_schema.sql` in the SQL Editor |
| `Forbidden use of secret API key in browser` | You called Supabase from PowerShell `Invoke-RestMethod`; use Python instead |
| Call connects but never answers | Watch the `[VAD]` energy logs; the VAD trigger thresholds may need tuning |
