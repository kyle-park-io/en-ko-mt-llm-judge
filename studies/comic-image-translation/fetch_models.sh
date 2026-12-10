#!/usr/bin/env bash
# 만화 이미지 연구(PLAN.md 0절, 8절)의 모델 내려받기.
# 에이전트 세션이 아니라 사용자가 따로 연 WSL 터미널에서 실행한다(전역 지시: 1GB 넘는 내려받기).
# 받는 것과 크기는 2026-12-03 Hugging Face API(tree)와 PyPI에서 읽은 값이다. 걸리는 시간은 측정하지 않았다.
#   uv sync가 더하는 bitsandbytes 0.50.2(MIT), paddlepaddle 3.3.1(Apache-2.0): 내려받기 약 0.25GB
#   Qwen/Qwen3-VL-4B-Instruct(Apache-2.0): 8.89GB
#   florence-community/Florence-2-large(MIT, transformers에 들어 있는 Florence2 꼴): 1.56GB
#   PaddlePaddle/PP-OCRv5_server_det, PP-OCRv5_server_rec(Apache-2.0): 합해 0.18GB
# 디스크는 합해 약 10.9GB를 쓴다. 모델은 Hugging Face 캐시(~/.cache/huggingface/hub/)에 둔다.
# 메모리를 넘지 않게 내려받기만 하고 모델을 메모리에 올리지 않는다.
set -euo pipefail
trap 'echo "내려받기가 중간에 멈췄습니다. 위 오류 줄을 Claude Code 세션에 붙여 넣으세요. 다시 실행하면 받은 파일은 건너뜁니다."' ERR

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
if ! command -v uv >/dev/null; then
  echo "uv가 없습니다. 'brew install uv'로 설치한 뒤 이 스크립트를 다시 실행하세요."
  exit 1
fi
df -h "$HOME" | tail -1
uv sync
for repo in Qwen/Qwen3-VL-4B-Instruct florence-community/Florence-2-large \
            PaddlePaddle/PP-OCRv5_server_det PaddlePaddle/PP-OCRv5_server_rec; do
  echo "받는 중: $repo"
  uv run python -c "import sys; from huggingface_hub import snapshot_download; print(snapshot_download(sys.argv[1]))" "$repo"
done
df -h "$HOME" | tail -1
echo "내려받기를 마쳤습니다. Claude Code 세션에 「모델 받았어」를 보내세요."
