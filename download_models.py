"""
download_models.py
Run this script once to download all required models.
Usage: python download_models.py
"""
import os
import shutil
import urllib.request
from huggingface_hub import snapshot_download, hf_hub_download

from dotenv import load_dotenv

BASE = os.path.dirname(os.path.abspath(__file__))

# Load .env from root or db/.env
load_dotenv(os.path.join(BASE, ".env"))
load_dotenv(os.path.join(BASE, "db", ".env"))

HF_TOKEN = os.getenv("HF_TOKEN")

if HF_TOKEN:
    print(f"🔑 Using HF_TOKEN from .env")
else:
    print(f"ℹ️  No HF_TOKEN found in .env (proceeding with public access)")

# ── 1. Whisper STT ────────────────────────────────────────────
whisper_dir = os.path.join(BASE, "models", "whisper")
if os.path.exists(os.path.join(whisper_dir, "model.bin")):
    print("\n[1/5] Whisper STT already downloaded ✅")
else:
    print("\n[1/5] Whisper STT (faster-whisper small)...")
    snapshot_download(
        repo_id="Systran/faster-whisper-small",
        local_dir=whisper_dir,
        token=HF_TOKEN,
        ignore_patterns=["*.msgpack", "*.h5", "flax_model*", "tf_model*"]
    )
    print("✅ Whisper done → models/whisper/")

# ── 2. Phi-4-mini GGUF ───────────────────────────────────────
llm_dir = os.path.join(BASE, "models", "llm")
target_gguf = os.path.join(llm_dir, "Phi-4-mini-instruct-Q5_K_M.gguf")
if os.path.exists(target_gguf):
    print("\n[2/5] Phi-4-mini LLM GGUF already downloaded ✅")
else:
    print("\n[2/5] Phi-4-mini LLM (GGUF Q5_K_M)...")
    os.makedirs(llm_dir, exist_ok=True)
    downloaded_path = hf_hub_download(
        repo_id="bartowski/microsoft_Phi-4-mini-instruct-GGUF",
        filename="microsoft_Phi-4-mini-instruct-Q5_K_M.gguf",
        local_dir=llm_dir,
        token=HF_TOKEN
    )
    if downloaded_path != target_gguf and os.path.exists(downloaded_path):
        os.replace(downloaded_path, target_gguf)
    print("✅ Phi-4-mini done → models/llm/Phi-4-mini-instruct-Q5_K_M.gguf")

# ── 3. Silero VAD ONNX ───────────────────────────────────────
vad_path = os.path.join(BASE, "models", "silero_vad.onnx")
if os.path.exists(vad_path):
    print("\n[3/5] Silero VAD already downloaded ✅")
else:
    print("\n[3/5] Silero VAD (ONNX)...")
    os.makedirs(os.path.join(BASE, "models"), exist_ok=True)
    try:
        hf_hub_download(
            repo_id="deepghs/silero-vad-onnx",
            filename="silero_vad.onnx",
            local_dir=os.path.join(BASE, "models"),
            token=HF_TOKEN
        )
    except Exception as e:
        print(f"HF download failed ({e}), attempting direct github download...")
        url = "https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx"
        urllib.request.urlretrieve(url, vad_path)
    print("✅ Silero VAD done → models/silero_vad.onnx")

# ── 4. IndicTrans2: Malayalam → English ──────────────────────
indic_dir = os.path.join(BASE, "models", "indictrans2")
if os.path.exists(os.path.join(indic_dir, "model.safetensors")) or os.path.exists(os.path.join(indic_dir, "pytorch_model.bin")):
    print("\n[4/5] IndicTrans2 ml→en model already downloaded ✅")
else:
    print("\n[4/5] IndicTrans2 ml→en model (1B params, ~4GB)...")
    snapshot_download(
        repo_id="ai4bharat/indictrans2-indic-en-1B",
        local_dir=indic_dir,
        token=HF_TOKEN,
        ignore_patterns=["*.msgpack", "*.h5", "flax_model*", "tf_model*", "rust_model*"]
    )
    print("✅ ml→en translation done → models/indictrans2/")

# ── 5. IndicTrans2: English → Malayalam ──────────────────────
en_indic_dir = os.path.join(BASE, "models", "en-indictrans2")
if os.path.exists(os.path.join(en_indic_dir, "model.safetensors")) or os.path.exists(os.path.join(en_indic_dir, "pytorch_model.bin")):
    print("\n[5/5] IndicTrans2 en→ml model already downloaded ✅")
else:
    print("\n[5/5] IndicTrans2 en→ml model (1B params, ~4GB)...")
    snapshot_download(
        repo_id="ai4bharat/indictrans2-en-indic-1B",
        local_dir=en_indic_dir,
        token=HF_TOKEN,
        ignore_patterns=["*.msgpack", "*.h5", "flax_model*", "tf_model*", "rust_model*"]
    )
    print("✅ en→ml translation done → models/en-indictrans2/")

print("\n" + "="*60)
print("🎉 ALL MODELS DOWNLOADED SUCCESSFULLY!")
print("="*60)
print("\nModel locations:")
print("  models/whisper/")
print("  models/llm/Phi-4-mini-instruct-Q5_K_M.gguf")
print("  models/silero_vad.onnx")
print("  models/indictrans2/")
print("  models/en-indictrans2/")
