#!/usr/bin/env bash
# 데스크탑 요청서(desktop-requests/2026-12-03-desktop.md) 1절 3번의 내려받기.
# 에이전트 세션이 아니라 사용자가 따로 연 WSL 터미널에서 실행한다(전역 지시: 1GB 넘는 내려받기).
# 받는 것과 크기는 2026-12-03 노트북에서 측정한 값이다. 걸리는 시간은 측정하지 않았다.
#   uv sync가 만드는 .venv: 5.7GB(torch, transformers, unbabel-comet 포함)
#   Unbabel/wmt22-comet-da: 2.2GB(Apache-2.0)
#   Helsinki-NLP/opus-mt-tc-big-en-ko: 403MB(CC-BY-4.0)
# 디스크는 합해 약 8.3GB를 쓴다. 모델은 Hugging Face 캐시(~/.cache/huggingface/hub/)에 둔다.
set -euo pipefail
trap 'echo "내려받기가 중간에 멈췄습니다. 위 오류 줄을 데스크탑 Claude Code 세션에 붙여 넣으세요."' ERR

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
if ! command -v uv >/dev/null; then
  echo "uv가 없습니다. 'brew install uv'로 설치한 뒤 이 스크립트를 다시 실행하세요."
  exit 1
fi
df -h "$HOME" | tail -1
uv sync
uv run python -c "from comet import download_model; print(download_model('Unbabel/wmt22-comet-da'))"
uv run python -c "from huggingface_hub import snapshot_download; print(snapshot_download('Helsinki-NLP/opus-mt-tc-big-en-ko'))"
df -h "$HOME" | tail -1
echo "내려받기를 마쳤습니다. 데스크탑 Claude Code 세션에 「요청서 2절부터 해」를 보내세요."
