"""Translate the English `why` of the 120 en-ko degradations into Korean for the result viewer (viewer/README.md).

Four batched Claude CLI calls of 30 items (claude-sonnet-5-5), run 2026-12-10: about 21 seconds and $0.04 a call.
Items already in the output are not asked again, so a stopped run resumes.
Writes results/degradations-why-ko.json ({page: Korean sentence}).

Usage: uv run python studies/comic-image-translation/translate_why.py
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "src"))
from translation_pipeline.claude_cli import ask  # noqa: E402

SRC = HERE / "cases/degradations"
OUT = HERE / "results/degradations-why-ko.json"
PROMPT = """아래 JSON은 만화 페이지 번역 시험 항목마다, 고친 한국어 대사가 그림의 무엇과 어긋나는지 적은 영어 문장입니다. 문장마다 자연스러운 한국어 한 문장으로 옮기고, 한국어 대사와 의성어는 원문 그대로 둡니다. 문장은 합니다체로 맺습니다. 다른 말 없이 같은 키의 JSON 객체 하나로 답합니다.

{batch}"""


def main() -> None:
    items = {p.stem: json.loads(p.read_text(encoding="utf-8"))["why"] for p in sorted(SRC.glob("*.json"))}
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    keys = [k for k in items if k not in done]
    for i in range(0, len(keys), 30):
        batch = {k: items[k] for k in keys[i:i + 30]}
        r = ask(PROMPT.format(batch=json.dumps(batch, ensure_ascii=False, indent=1)), model="claude-sonnet-5-5")
        got = json.loads(re.search(r"\{.*\}", r.text, re.S).group(0))
        done.update({k: got[k] for k in batch if k in got})
        OUT.write_text(json.dumps(dict(sorted(done.items())), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(done)}/{len(items)} {r.seconds:.0f}s ${r.cost_usd}", flush=True)


if __name__ == "__main__":
    main()
