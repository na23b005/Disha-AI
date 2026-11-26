import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from IndicTransToolkit.processor import IndicProcessor
import re
import os

# 🔒 PRODUCTION TIP: We use CPU for translation to save 3080 Ti VRAM 
# for the STT (Whisper) and LLM (Phi-4). On an i9, this is sub-200ms.
DEVICE = "cpu"

# Course names in Malayalam -> English before ml->en translation.
# Each pattern also eats the case ending, e.g. "ബി.ടെക്കിന്റെ" ("of B.Tech") -> "B.Tech".
PRE_MAP = {
    r"ബി\.?\s?ടെക്[ഀ-ൿ]*": "B.Tech",
    r"എം\.?\s?ടെക്[ഀ-ൿ]*": "M.Tech",
    r"എം\.?\s?സി\.?\s?എ[ഀ-ൿ]*": "MCA",
    r"എം\.?\s?ബി\.?\s?എ[ഀ-ൿ]*": "MBA",
}
# Before en->ml: IndicTrans2 drops or garbles "B.Tech"/"M.Tech" but keeps "BTech"/"MTech"
EN_PRE_MAP = {r"\bB\.\s?Tech\b": "BTech", r"\bM\.\s?Tech\b": "MTech"}
# English course names left in the en->ml output -> Malayalam
POST_MAP = {"B.Tech": "ബി.ടെക്", "M.Tech": "എം.ടെക്", "MCA": "എം.സി.എ", "MBA": "എം.ബി.എ"}

class Translator:
    def __init__(self, directions=("ml-en", "en-ml")):
        self.models = {}
        self.tokenizers = {}
        self.directions = directions
        self.ip = IndicProcessor(inference=True)

        for direction in directions:
            if direction == "ml-en":
                model_name = "models/indictrans2"
                src_lang, tgt_lang = "mal_Mlym", "eng_Latn"
            elif direction == "en-ml":
                model_name = "models/en-indictrans2"
                src_lang, tgt_lang = "eng_Latn", "mal_Mlym"
            else:
                continue

            print(f"🔄 Loading {direction} translation model: {model_name}...")
            tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
            model = AutoModelForSeq2SeqLM.from_pretrained(
                model_name,
                trust_remote_code=True
            ).to(DEVICE)

            self.models[direction] = model
            self.tokenizers[direction] = tokenizer
            setattr(self, f"{direction}_src_lang", src_lang)
            setattr(self, f"{direction}_tgt_lang", tgt_lang)

        print("✅ Translator initialized successfully on CPU.\n")

    def _pre_map(self, text: str, direction: str) -> str:
        if direction == "ml-en":
            for pattern, english in PRE_MAP.items():
                text = re.sub(pattern, english, text)
        elif direction == "en-ml":
            for pattern, fixed in EN_PRE_MAP.items():
                text = re.sub(pattern, fixed, text, flags=re.IGNORECASE)
        return text

    def _post_map(self, text: str, direction: str) -> str:
        if direction == "en-ml":
            for english, malayalam in POST_MAP.items():
                text = text.replace(english, malayalam)
        
        # [FIX 1] Corrected 're.re.sub' to 're.sub'
        return re.sub(r"<.*?>", "", text).strip()

    def translate(self, text: str, direction="ml-en") -> str:
        if direction not in self.models or not text.strip():
            return text

        model = self.models[direction]
        tokenizer = self.tokenizers[direction]
        src_lang = getattr(self, f"{direction}_src_lang")
        tgt_lang = getattr(self, f"{direction}_tgt_lang")

        # 1. Domain Mapping
        text_pre = self._pre_map(text, direction)
        
        # 2. IndicTrans Pre-processing
        batch = self.ip.preprocess_batch([text_pre], src_lang=src_lang, tgt_lang=tgt_lang)
        inputs = tokenizer(batch, padding=True, truncation=True, return_tensors="pt").to(DEVICE)

        # 3. Inference
        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=128,
                num_beams=1,
                do_sample=False,
                use_cache=False  # [FIX 2] Critical: Disables KV cache to prevent 'NoneType' shape error
            )

        # 4. Post-processing
        decoded = tokenizer.batch_decode(output_ids, skip_special_tokens=True)
        translated = self.ip.postprocess_batch(decoded, lang=tgt_lang)[0]
        return self._post_map(translated, direction)