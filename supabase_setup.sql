-- ============================================================
-- Disha AI Backend — Supabase Table Setup
-- Paste this entire block into Supabase → SQL Editor → Run
-- ============================================================

-- 1. Caller Profiles (one row per unique caller phone number)
create table if not exists caller_profiles (
  id uuid primary key default gen_random_uuid(),
  phone_hash text unique not null,
  total_calls int default 0,
  last_seen timestamptz default now(),
  created_at timestamptz default now()
);

-- 2. Call Sessions (one row per phone call)
create table if not exists call_sessions (
  id uuid primary key default gen_random_uuid(),
  freeswitch_uuid text,
  phone_hash text,
  status text default 'ongoing',
  handled_by text default 'ai',
  language_detected text default 'ml',
  stt_quality text,
  ended_at timestamptz,
  created_at timestamptz default now()
);

-- 3. Call Messages (transcript — every user and AI utterance)
create table if not exists call_messages (
  id uuid primary key default gen_random_uuid(),
  call_id uuid references call_sessions(id) on delete cascade,
  speaker text,             -- 'user' or 'ai'
  raw_text text,
  normalized_text text,
  confidence float,
  created_at timestamptz default now()
);

-- 4. AI Processing Steps (latency trace for each pipeline step)
create table if not exists ai_processing_steps (
  id uuid primary key default gen_random_uuid(),
  call_id uuid,
  step_type text,           -- 'STT', 'LLM', 'TTS', 'translate_ml_en', etc.
  input_data jsonb,
  output_data jsonb,
  status text,              -- 'success' or 'failed'
  latency_ms int,
  created_at timestamptz default now()
);

-- 5. Intent Logs (what the caller was asking about)
create table if not exists intent_logs (
  id uuid primary key default gen_random_uuid(),
  call_id uuid,
  intent text,              -- 'fee', 'seat', 'placement', 'general', etc.
  created_at timestamptz default now()
);

-- 6. Interest Signals (high-intent callers flagged for follow-up)
create table if not exists interest_signals (
  id uuid primary key default gen_random_uuid(),
  call_id uuid,
  caller_id uuid references caller_profiles(id),
  quota_type text default 'general',
  strength text default 'HIGH',
  created_at timestamptz default now()
);

-- 7. Consultation Requests (callers who agreed to a callback)
create table if not exists consultation_requests (
  id uuid primary key default gen_random_uuid(),
  call_id uuid,
  caller_phone text,
  caller_name text,
  pcm_marks text,           -- Physics/Chemistry/Maths marks
  status text default 'pending',
  created_at timestamptz default now()
);

-- Done!
select 'All 7 tables created successfully!' as result;
