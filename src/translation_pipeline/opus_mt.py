"""opus-mt (Marian) translation on this machine, shared by the studies.

Moved from studies/translation-quality-evaluation/translate_open_model.py on 2026-12-03 so the
comic study can use the same model and tokenizer fix; the calls and settings are unchanged.
"""

from __future__ import annotations

import json
from pathlib import Path

import torch
from transformers import MarianMTModel, MarianTokenizer


def fixed_tokenizer(name: str, work: Path) -> MarianTokenizer:
    """The hub's vocab.json for opus-mt-tc-big-en-ko does not match its sentencepiece models, so
    most English words become <unk> and the output is nonsense ("The future of global capital
    market access is borderless." gave "process 나오미 .", 2026-12-03). Same fault and fix as the
    ko-en model: https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-ko-en/discussions/5 and
    https://github.com/Helsinki-NLP/OPUS-MT-train/issues/81. The vocabularies are rebuilt from the
    two .spm files (piece id = model id, pad last) into a git-ignored copy of the tokenizer.
    """
    fixed = work / "models" / f"{name.split('/')[-1]}-tokenizer"
    if not (fixed / "target_vocab.json").exists():
        tok = MarianTokenizer.from_pretrained(name)
        tok.save_pretrained(fixed)
        for spm, file in ((tok.spm_source, "vocab.json"), (tok.spm_target, "target_vocab.json")):
            vocab = {spm.id_to_piece(i): i for i in range(spm.get_piece_size())}
            vocab[tok.pad_token] = tok.pad_token_id
            (fixed / file).write_text(json.dumps(vocab, ensure_ascii=False))
        cfg = json.loads((fixed / "tokenizer_config.json").read_text())
        cfg["separate_vocabs"] = True
        (fixed / "tokenizer_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
    return MarianTokenizer.from_pretrained(fixed)


class OpusMT:
    def __init__(self, name: str, work: Path):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = fixed_tokenizer(name, work) if name.endswith("opus-mt-tc-big-en-ko") else MarianTokenizer.from_pretrained(name)
        self.model = MarianMTModel.from_pretrained(name).to(self.device).eval()

    def translate_lines(self, lines: list[str]) -> list[str]:
        # One post has 219 lines; all in one beam-search batch filled the 4 GB GPU and ran for minutes.
        return [t for i in range(0, len(lines), 16) for t in self.translate_batch(lines[i:i + 16])]

    def translate_batch(self, lines: list[str]) -> list[str]:
        if not lines:
            return []
        batch = self.tok(lines, return_tensors="pt", padding=True, truncation=True, max_length=512).to(self.device)
        with torch.no_grad():
            # A runaway output once took 303 s for one post; cap the length near the source's.
            cap = int(batch["input_ids"].shape[1] * 3) + 16
            gen = self.model.generate(**batch, max_new_tokens=min(cap, 512), num_beams=4)
        return self.tok.batch_decode(gen, skip_special_tokens=True)
