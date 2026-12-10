"""MADLAD-400-3B (google/madlad400-3b-mt, Apache-2.0) translation on the desktop GPU, the second
open model of the main study (PLAN.md section 4, decision 0003: one adapter per solution class).

The model is T5 with 3 billion parameters; its float32 checkpoint is 11.76 GB, so it does not fit
the 6 GB GPU in float32 or float16 (about 6 GB of weights alone). It is loaded in 4 bits (nf4) with
bitsandbytes and computes in float32: LLM.int8 failed on the GTX 1660 SUPER with "cublasLt ran into
an error!" in _int8_linear_matmul_impl (2026-12-09), and T5 weights can overflow in float16. The target language is chosen with a
prefix token, "<2ko>" for Korean (model card). Generation follows the opus-mt adapter: beam search
with four beams and an output cap near the source length, so the two open models differ only in the
model.
"""

from __future__ import annotations

import torch
from transformers import AutoTokenizer, BitsAndBytesConfig, T5ForConditionalGeneration

NAME = "google/madlad400-3b-mt"


class Madlad:
    def __init__(self, name: str = NAME, target: str = "ko", bits: int = 4):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.prefix = f"<2{target}> "
        self.tok = AutoTokenizer.from_pretrained(name)
        quant = BitsAndBytesConfig(load_in_8bit=True) if bits == 8 else BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float32)
        self.model = T5ForConditionalGeneration.from_pretrained(name, quantization_config=quant,
                                                                device_map={"": 0}).eval()

    def translate_lines(self, lines: list[str]) -> list[str]:
        return [t for i in range(0, len(lines), 8) for t in self.translate_batch(lines[i:i + 8])]

    def translate_batch(self, lines: list[str]) -> list[str]:
        if not lines:
            return []
        batch = self.tok([self.prefix + l for l in lines], return_tensors="pt", padding=True, truncation=True,
                         max_length=512).to(self.model.device)
        with torch.no_grad():
            cap = int(batch["input_ids"].shape[1] * 3) + 16
            gen = self.model.generate(**batch, max_new_tokens=min(cap, 512), num_beams=4)
        return self.tok.batch_decode(gen, skip_special_tokens=True)
