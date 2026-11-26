-- Makes the existing Supabase tables match what the backend code writes.
-- Run once in Supabase -> SQL Editor. Keeps all existing rows.

-- 1. db/ai_repo.py writes "input" and "output", the table has "input_data" / "output_data"
alter table ai_processing_steps rename column input_data to input;
alter table ai_processing_steps rename column output_data to output;

-- 2. db/ai_repo.py writes to "call_intents" with a "confidence" column, the table is "intent_logs"
alter table intent_logs rename to call_intents;
alter table call_intents add column confidence real;

-- 3. db/snapshot_repo.py reads "admission_baseline", which does not exist
create table admission_baseline (
  id uuid primary key default gen_random_uuid(),
  quota_type text,
  estimated_range text,
  confidence_level text,
  date date default current_date
);

-- Tell the Supabase API to pick up the changes now
notify pgrst, 'reload schema';
