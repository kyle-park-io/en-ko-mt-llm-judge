#!/usr/bin/env bash
# Experiment C2: the comic study in the Korean -> English direction (results under results/ko-en/).
#
#   C2-1  Pepper&Carrot 120 pages: claude-text and claude-image translations, judged three times
#         with claude-r3 together with the official English edition.
#   C2-2  WIPO 20 pages: the same two translations and the official English, judged three times.
#   C2-3  the A3 experiment reversed: one image-contradicting error put into each official English
#         page, judged once each by the text, image and blank-image conditions (claude).
#
# Resumable: every step skips what is already in its result files, so after a stop run the same
# command again. Logs go to .work/c2-logs/. Nothing of the en-ko results is touched.
#
# Run (from the repository root or the worktree that holds this branch), in the background:
#   systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 \
#     nohup bash studies/comic-image-translation/run_c2.sh > .work/c2-logs/run_c2.out 2>&1 &
# Knobs: C2_WORKERS (judge calls sent at once, default 4), C2_PYTHON (python with the project installed).
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORKERS="${C2_WORKERS:-4}"
if [ -z "${C2_PYTHON:-}" ]; then
  if [ -x "$ROOT/.venv/bin/python" ]; then C2_PYTHON="$ROOT/.venv/bin/python"
  else C2_PYTHON="$HOME/code/translation-pipeline/.venv/bin/python"; fi
fi
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
LOGS="$ROOT/.work/c2-logs"
mkdir -p "$LOGS"
cd "$HERE"
FAILED_FILE="$LOGS/failed-steps.txt"
: > "$FAILED_FILE"

stamp() { date '+%F %T'; }
step() {  # step <name> <command...>: run and log one step, note a failure in failed-steps.txt and go on
  local name="$1"; shift
  echo "$(stamp) 시작 $name"
  if "$@" >> "$LOGS/$name.log" 2>&1; then echo "$(stamp) 끝남 $name"; else
    echo "$(stamp) 실패 $name (로그 $LOGS/$name.log)"; echo "$name" >> "$FAILED_FILE"; fi
}

# 0. inputs: the Korean page images (120 requests, 1 per second), the WIPO Korean PDF (1 request) and its pages
step 0a-kr-images "$C2_PYTHON" fetch_pages.py --kr-images
step 0b-wipo-fetch "$C2_PYTHON" wipo_pages.py fetch --direction ko-en
step 0c-wipo-render "$C2_PYTHON" wipo_pages.py render --lang ko   # skipped when the 20 pages exist

# 1. generation that needs no earlier output, three at a time (different files)
step 1a-translate-text  "$C2_PYTHON" translate_pages.py --direction ko-en --engine claude-text &
step 1b-translate-image "$C2_PYTHON" translate_pages.py --direction ko-en --engine claude-image &
step 1c-degradations    "$C2_PYTHON" make_degradations.py --direction ko-en &
step 1d-wipo-translate  "$C2_PYTHON" wipo_pages.py translate --direction ko-en --workers 2 &
wait

# 2. judgments
step 2a-judge-c2-1 "$C2_PYTHON" judge_pages.py --direction ko-en --judge claude-r3 \
  --translations claude-text,claude-image,official --repeat 3 --workers "$WORKERS"
step 2b-judge-c2-2 "$C2_PYTHON" wipo_pages.py judge --direction ko-en --repeat 3 --workers "$WORKERS"
step 2c-judge-c2-3 "$C2_PYTHON" judge_pages.py --direction ko-en --judge claude --workers "$WORKERS"
step 2d-wipo-score "$C2_PYTHON" wipo_pages.py score --direction ko-en

echo "$(stamp) 모두 끝남. 실패한 단계: $(tr '\n' ' ' < "$FAILED_FILE" | sed 's/^$/없음/')"
[ ! -s "$FAILED_FILE" ]
