"""The open models of the desktop run (PLAN.md 8): Qwen3-VL as judge, translator, reader and
degradation checker; Florence-2 and PP-OCRv5 as readers.

Weights are read only from the local Hugging Face cache that fetch_models.sh fills
(local_files_only), so a missing model stops with the name of the script to run instead of
starting a download inside the experiment. Each model is loaded once per process.

Qwen3-VL-4B in 16 bits needs about 8.9 GB of weights, more than the desktop's 6 GB GTX 1660
Super, so it is loaded in 4 bits (bitsandbytes NF4). Turing cards have no native bfloat16, so the
compute dtype defaults to float16; --dtype bfloat16 is the fallback if float16 output comes back
empty or garbled.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

QWEN = "Qwen/Qwen3-VL-4B-Instruct"
FLORENCE = "florence-community/Florence-2-large"
PPOCR_DET = "PaddlePaddle/PP-OCRv5_server_det"
PPOCR_REC = "PaddlePaddle/PP-OCRv5_server_rec"
# Prompts written for claude -p say "Open page.jpg"; an open model gets the image in the message.
IMAGE_PHRASES = (("Open page.jpg, the comic page", "The attached image is the comic page"),
                 ("Open page.jpg, an English comic page", "The attached image is an English comic page"),
                 ("Open page.jpg, a comic page", "The attached image is a comic page"),
                 ("Open page.jpg, the page", "The attached image is the page"),
                 ("what page.jpg shows", "what the image shows"))


@dataclass
class Reply:
    text: str
    seconds: float
    cost_usd: str = ""


def for_open_model(prompt: str) -> str:
    for old, new in IMAGE_PHRASES:
        prompt = prompt.replace(old, new)
    return prompt


def local(repo: str) -> str:
    from huggingface_hub import snapshot_download
    try:
        return snapshot_download(repo, local_files_only=True)
    except Exception as e:
        raise SystemExit(f"{repo}가 이 컴퓨터의 Hugging Face 캐시에 없습니다. "
                         f"studies/comic-image-translation/fetch_models.sh를 먼저 실행합니다({type(e).__name__})")


class QwenVL:
    def __init__(self, dtype: str = "float16", max_new_tokens: int = 1024, max_pixels: int | None = None):
        import torch
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration
        self.torch = torch
        torch_dtype = getattr(torch, dtype)
        path = local(QWEN)
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                   bnb_4bit_compute_dtype=torch_dtype)
        self.model = Qwen3VLForConditionalGeneration.from_pretrained(
            path, quantization_config=quant, dtype=torch_dtype, device_map="cuda:0")
        self.processor = AutoProcessor.from_pretrained(path)
        self.max_new_tokens = max_new_tokens
        self.last_image_tokens = 0
        if max_pixels:
            self.set_max_pixels(max_pixels)

    def set_max_pixels(self, max_pixels: int) -> None:
        """Cap the image at max_pixels before it becomes visual tokens (one token per 32x32 pixels
        after the 2x2 merge). The checkpoint's preprocessor_config.json sets longest_edge to
        16,777,216, so a 1200x1660 page is read at full size, about 1,950 tokens."""
        ip = self.processor.image_processor
        ip.size = {"shortest_edge": ip.size["shortest_edge"], "longest_edge": max_pixels}
        if hasattr(ip, "max_pixels"):
            ip.max_pixels = max_pixels

    def ask(self, prompt: str, *, system: str | None = None, image: Path | None = None) -> Reply:
        messages = []
        if system:
            messages.append({"role": "system", "content": [{"type": "text", "text": system}]})
        content = [{"type": "image", "image": str(image)}] if image else []
        content.append({"type": "text", "text": for_open_model(prompt)})
        messages.append({"role": "user", "content": content})
        inputs = self.processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                    return_dict=True, return_tensors="pt").to(self.model.device)
        grid = inputs.get("image_grid_thw")
        self.last_image_tokens = int(grid.prod(-1).sum()) // 4 if grid is not None else 0
        started = time.monotonic()
        with self.torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens, do_sample=False)
        self.torch.cuda.synchronize()
        seconds = time.monotonic() - started
        text = self.processor.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        return Reply(text.strip(), seconds)


class Florence:
    """Florence-2-large with the <OCR_WITH_REGION> task, one item per detected text line."""

    def __init__(self, dtype: str = "float16"):
        import torch
        from transformers import AutoProcessor, Florence2ForConditionalGeneration
        self.torch, self.dtype = torch, getattr(torch, dtype)
        path = local(FLORENCE)
        self.model = Florence2ForConditionalGeneration.from_pretrained(path, dtype=self.dtype).to("cuda:0")
        self.processor = AutoProcessor.from_pretrained(path)

    def read(self, image: Path) -> tuple[list[str], float, str]:
        from transformers.image_utils import load_image
        task = "<OCR_WITH_REGION>"
        img = load_image(str(image))
        inputs = self.processor(text=task, images=img, return_tensors="pt").to("cuda:0")
        inputs["pixel_values"] = inputs["pixel_values"].to(self.dtype)
        started = time.monotonic()
        with self.torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=1024, num_beams=3, do_sample=False)
        self.torch.cuda.synchronize()
        seconds = time.monotonic() - started
        raw = self.processor.batch_decode(out, skip_special_tokens=False)[0]
        parsed = self.processor.post_process_generation(raw, task=task, image_size=(img.width, img.height))
        lines = [t.replace("</s>", "").replace("<s>", "").strip() for t in parsed[task]["labels"]]
        return [t for t in lines if t], seconds, raw


class PPOCR:
    """PP-OCRv5 server detection and recognition on the CPU (paddlepaddle is the CPU build)."""

    def __init__(self):
        from paddleocr import PaddleOCR
        self.ocr = PaddleOCR(text_detection_model_name="PP-OCRv5_server_det", text_detection_model_dir=local(PPOCR_DET),
                             text_recognition_model_name="PP-OCRv5_server_rec", text_recognition_model_dir=local(PPOCR_REC),
                             use_doc_orientation_classify=False, use_doc_unwarping=False,
                             use_textline_orientation=False, device="cpu",
                             # paddlepaddle 3.3.1 with oneDNN on the CPU stops with NotImplementedError
                             # ConvertPirAttribute2RuntimeAttribute (desktop 2026-12-04 15:10; PaddleOCR issue
                             # 17955 reports the same on 3.3.1 and enable_mkldnn=False as the way past it).
                             enable_mkldnn=False,
                             # With oneDNN off the server detector at the PaddleX default (limit_type min, side 64, so
                             # pages go in at full size, up to 1200x1660) passed the request's 8G scope and was OOM-killed;
                             # the longest side at 1280 peaked at 7.2 GB, at 960 at 4.6 GB with 17 s a page (desktop
                             # 2026-12-05 13:00, page E02P01). 960 on the longest side is the PaddleOCR 2.x inference
                             # default (det_limit_type max, det_limit_side_len 960).
                             text_det_limit_type="max", text_det_limit_side_len=960)

    def read(self, image: Path) -> tuple[list[str], float, str]:
        started = time.monotonic()
        result = self.ocr.predict(str(image))
        seconds = time.monotonic() - started
        lines = [t for r in result for t in r["rec_texts"] if t.strip()]
        return lines, seconds, "\n".join(lines)


_loaded: dict[str, object] = {}


def get(name: str, **kwargs):
    """One loaded model per process: qwen, florence2 or ppocr."""
    if name not in _loaded:
        _loaded[name] = {"qwen": QwenVL, "florence2": Florence, "ppocr": PPOCR}[name](**kwargs)
    return _loaded[name]
