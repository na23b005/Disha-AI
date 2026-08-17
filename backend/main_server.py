import uvicorn
import logging
import sys
import os

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    print("🚀 Starting Zentry AI (Twilio Edition)...")
    from backend.twilio_server import app
    uvicorn.run(app, host="0.0.0.0", port=5001, log_level="info", reload=False)
