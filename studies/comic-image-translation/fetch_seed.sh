#!/usr/bin/env bash
# 트랙 B3(docs/program/PLAN.md 3절)의 모델 내려받기. 사용자가 따로 연 WSL 터미널에서 실행한다(전역 지시: 1GB 넘는 내려받기).
# 받는 것: naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B, model.safetensors 3,171,119,736바이트와 토크나이저 파일
#   (2026-12-06 Hugging Face API로 읽은 값). 디스크 약 3.2GB, 모델을 메모리에 올리지 않는다.
# 이 모델은 라이선스(HyperCLOVA X SEED Model License Agreement) 동의가 필요한 gated 모델이라, 로그인 없이 받으면 HTTP 401이 난다.
# 먼저 브라우저에서 모델 페이지의 동의를 마치고 읽기(Read) 토큰을 만든 뒤 이 스크립트를 실행한다.
# 토큰 종류는 'Read'로 고른다. 2026-12-07 범위를 고른 fine-grained 토큰(내 리포지토리 읽기만)은 gated 모델에서 403을 받았다.
# 토큰은 huggingface_hub의 기본 자리(~/.cache/huggingface/token)에 저장되고 화면에 찍지 않는다.
set -euo pipefail
trap 'echo "내려받기가 중간에 멈췄습니다. 위 오류 줄을 Claude Code 세션에 붙여 넣으세요. 다시 실행하면 받은 파일은 건너뜁니다."' ERR

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
REPO=naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B
if ! uv run hf auth whoami >/dev/null 2>&1; then
  read -rsp 'Hugging Face 읽기 토큰(hf_로 시작)을 붙여 넣고 Enter: ' HF_TOKEN_INPUT; echo
  HF_TOKEN_INPUT="$HF_TOKEN_INPUT" uv run python -c "import os; from huggingface_hub import login; login(token=os.environ['HF_TOKEN_INPUT'], add_to_git_credential=False)" >/dev/null
  unset HF_TOKEN_INPUT
fi
df -h "$HOME" | tail -1
uv run python -c "import sys; from huggingface_hub import snapshot_download; print(snapshot_download(sys.argv[1]))" "$REPO"
df -h "$HOME" | tail -1
echo "SEED 1.5B 내려받기를 마쳤습니다. Claude Code 세션에 「SEED 받았어」를 보내세요."
