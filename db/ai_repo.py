# db/ai_repo.py
from db.client import init_supabase

# db/ai_repo.py
import json

def log_processing_step(call_id, step_type, input_data=None, output_data=None, status="success", latency_ms=None):
    try:
        sb = init_supabase()
        
        if input_data and not isinstance(input_data, (dict, list)):
            input_data = {"raw_content": str(input_data)}
            
        if output_data and not isinstance(output_data, (dict, list)):
            output_data = {"raw_content": str(output_data)}

        # Try with input/output first, fallback to input_data/output_data
        payload = {
            "call_id": call_id,
            "step_type": step_type,
            "input": input_data,
            "output": output_data,
            "status": status,
            "latency_ms": latency_ms
        }
        try:
            sb.table("ai_processing_steps").insert(payload).execute()
        except Exception:
            payload["input_data"] = payload.pop("input")
            payload["output_data"] = payload.pop("output")
            sb.table("ai_processing_steps").insert(payload).execute()
    except Exception as e:
        print(f"⚠️ DB log_processing_step error (non-fatal): {e}")

def log_intent(call_id, intent, confidence=None):
    try:
        sb = init_supabase()
        try:
            sb.table("call_intents").insert({
                "call_id": call_id,
                "intent": intent,
                "confidence": confidence
            }).execute()
        except Exception:
            sb.table("intent_logs").insert({
                "call_id": call_id,
                "intent": intent
            }).execute()
    except Exception as e:
        print(f"⚠️ DB log_intent error (non-fatal): {e}")


