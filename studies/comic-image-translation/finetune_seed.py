"""Work B3 (docs/program/PLAN.md 3, question B4): LoRA fine-tuning of HyperCLOVAX-SEED-Text-Instruct-1.5B
on the official Korean of Pepper&Carrot, compared with the same model before training.

Split by episode (PLAN.md 13.2): pages of episodes 1-24 whose English and Korean bubbles align (and are
not credit pages) are the training data; the selected evaluation pages of episode 25 and later are
translated before and after training. Training on whole pages keeps each line's context, and the
output format (one numbered Korean line per English item) is the one the other engines produced.

The model loads in 4 bits (bitsandbytes NF4) so it fits the desktop's 6 GB GTX 1660 SUPER next to the
display; only the LoRA adapter is saved (.work/seed-lora/), because the C: drive holding the WSL disk
had 5 GB free on 2026-12-08 (docs/tasks.md).

    uv run python studies/comic-image-translation/finetune_seed.py data
    uv run python studies/comic-image-translation/finetune_seed.py translate [--adapter .work/seed-lora] [--limit 2]
    uv run python studies/comic-image-translation/finetune_seed.py train [--max-steps 4]

translate writes results/translations/seed-base/ or seed-lora/ (skipping pages already there); judge
them with judge_pages.py --translations seed-base,seed-lora.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time

import torch

from page_cases import HERE, RESULTS, ROOT, TRANSLATIONS, WORK, Page, episode_number, selected_pages
from translation_pipeline.comic_pages import align, bubbles

MODEL = "naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B"
ADAPTER = ROOT / ".work" / "seed-lora"
TRAIN_LAST_EPISODE = 24
SYSTEM = "You translate comic lettering from English into natural Korean for Korean readers."


def prompt_of(en: list[str]) -> str:
    items = "\n".join(f"{i}. {t}" for i, t in enumerate(en, 1))
    return ("Translate the English lettering of this comic page into Korean. Reply with one line per item, "
            "numbered like the English, and nothing else.\n\n" + items)


def answer_of(kr: list[str]) -> str:
    return "\n".join(f"{i}. {t}" for i, t in enumerate(kr, 1))


def train_pages() -> list[tuple[list[str], list[str]]]:
    out = []
    for r in csv.DictReader((HERE / "cases" / "comic-pages.csv").open()):
        if episode_number(r["episode"]) > TRAIN_LAST_EPISODE or r["credits"] == "1" or r["aligned"] != "1":
            continue
        en, kr = (bubbles((WORK / "svg" / r["episode"] / l / f"{r['page']}.svg").read_bytes()) for l in ("en", "kr"))
        pairs = align(en, kr)
        if pairs:
            out.append(([a.text for a, _ in pairs], [b.text for _, b in pairs]))
    return out


def eval_pages(limit: int = 0) -> list[Page]:
    pages = [p for p in selected_pages() if episode_number(p.episode) > TRAIN_LAST_EPISODE]
    return pages[:limit] if limit else pages


def load(adapter: str = ""):
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(MODEL)
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    model = AutoModelForCausalLM.from_pretrained(MODEL, quantization_config=quant, device_map={"": 0})
    if adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter)
    return tok, model


def chat(tok, en: list[str], kr: list[str] | None = None) -> str:
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt_of(en)}]
    if kr is None:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return tok.apply_chat_template(msgs + [{"role": "assistant", "content": answer_of(kr)}], tokenize=False)


def parse(reply: str, n: int) -> list[str]:
    lines = {}
    for line in reply.splitlines():
        m = re.match(r"\s*(\d+)[.)]\s*(.*)", line)
        if m and 1 <= int(m.group(1)) <= n and int(m.group(1)) not in lines:
            lines[int(m.group(1))] = m.group(2).strip()
    return [lines.get(i, "") for i in range(1, n + 1)]


def cmd_data(_args) -> None:
    tr, ev = train_pages(), eval_pages()
    print(f"학습 페이지 {len(tr)}개, 항목 쌍 {sum(len(e) for e, _ in tr)}개(에피소드 1부터 {TRAIN_LAST_EPISODE}까지, 크레딧 페이지 뺌)")
    print(f"평가 페이지 {len(ev)}개(에피소드 {TRAIN_LAST_EPISODE + 1}부터의 선택 페이지)")


def cmd_translate(args) -> None:
    engine = "seed-lora" if args.adapter else "seed-base"
    out_dir = TRANSLATIONS / engine
    out_dir.mkdir(parents=True, exist_ok=True)
    tok, model = load(args.adapter)
    model.eval()
    pages = eval_pages(args.limit)
    for n, p in enumerate(pages, 1):
        f = out_dir / f"{p.page}.json"
        if f.exists():
            continue
        ids = tok(chat(tok, p.en), return_tensors="pt").to(0)
        t0 = time.time()
        with torch.no_grad():
            gen = model.generate(**ids, max_new_tokens=60 * len(p.en) + 40, do_sample=False,
                                 pad_token_id=tok.pad_token_id or tok.eos_token_id)
        reply = tok.decode(gen[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)
        korean = parse(reply, len(p.en))
        f.write_text(json.dumps({"page": p.page, "engine": engine, "korean": korean, "raw": reply,
                                 "seconds": round(time.time() - t0, 1)}, ensure_ascii=False, indent=1))
        print(f"{n}/{len(pages)} {p.page} {engine} {time.time() - t0:.1f}초 빈 줄 {korean.count('')}/{len(korean)} "
              f"GPU 최대 {torch.cuda.max_memory_allocated() / 2**30:.2f}GiB", flush=True)


def cmd_train(args) -> None:
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    tok, model = load()
    model = prepare_model_for_kbit_training(model)
    # peft 0.22.0 leaves activation checkpointing to the Transformers default; with 4.57.6 the embedding
    # output then carries no grad and backward fails, so the inputs are marked as requiring grad here.
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj"]))
    model.print_trainable_parameters()
    examples = []
    for en, kr in train_pages():
        prompt_ids = tok(chat(tok, en), add_special_tokens=False)["input_ids"]
        full_ids = tok(chat(tok, en, kr), add_special_tokens=False)["input_ids"][:args.max_len]
        labels = [-100] * min(len(prompt_ids), len(full_ids)) + full_ids[len(prompt_ids):]
        if any(x != -100 for x in labels[:len(full_ids)]):  # a page cut before its answer teaches nothing
            examples.append((full_ids, labels[:len(full_ids)]))
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr)
    steps = args.max_steps or args.epochs * len(examples) // args.accum
    g = torch.Generator().manual_seed(20261208)
    model.train()
    t0, step, k = time.time(), 0, 0
    while step < steps:
        for i in torch.randperm(len(examples), generator=g).tolist():
            ids, labels = (torch.tensor([x]).to(0) for x in examples[i])
            loss = model(input_ids=ids, labels=labels).loss / args.accum
            loss.backward()
            k += 1
            if k % args.accum == 0:
                opt.step()
                opt.zero_grad()
                step += 1
                print(f"걸음 {step}/{steps} 손실 {loss.item() * args.accum:.3f} {time.time() - t0:.0f}초 "
                      f"GPU 최대 {torch.cuda.max_memory_allocated() / 2**30:.2f}GiB", flush=True)
                if step >= steps:
                    break
    if not args.max_steps:
        model.save_pretrained(ADAPTER)
        print("어댑터 저장:", ADAPTER)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("data")
    t = sub.add_parser("translate")
    t.add_argument("--adapter", default="")
    t.add_argument("--limit", type=int, default=0)
    tr = sub.add_parser("train")
    tr.add_argument("--max-steps", type=int, default=0, help="예비 시험: 이만큼만 학습하고 저장하지 않음")
    tr.add_argument("--epochs", type=int, default=3)
    tr.add_argument("--accum", type=int, default=8)
    tr.add_argument("--lr", type=float, default=2e-4)
    tr.add_argument("--max-len", type=int, default=768)
    args = ap.parse_args()
    {"data": cmd_data, "translate": cmd_translate, "train": cmd_train}[args.cmd](args)


if __name__ == "__main__":
    main()
