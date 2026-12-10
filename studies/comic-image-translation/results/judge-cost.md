# 판정 한 번의 시간과 비용 (트랙 A2)

> 상태: 결과
> 날짜: 2026-12-06
> 계획: `docs/program/PLAN.md` 3절 트랙 A2

판정 시간과 비용 표는 지금까지 실행한 자동 판정 한 번이 걸린 시간과 비용을 판정 모델과 조건마다 모은 것이다. 새 실행 없이 이미 있는 결과 CSV의 `seconds`, `cost_usd`, `api_equivalent_usd` 열로 중앙값을 구했다. 판정 엔진을 고르는 사람이 품질 말고 무엇을 치르는지 보이려는 표다.

아래 표에서 비용은 `claude -p`가 알린 값이라 Claude Code의 시스템 지시문까지 든 상한이고, 구독으로 실행해 실제로 나간 돈은 0이다(결정 0003). Qwen은 데스크탑 GTX 1660 SUPER 6GB에서 4비트로 실행했고 돈이 들지 않는다. 오류 수는 답을 해석하지 못하거나 실행이 실패한 판정 수다.

| 판정 모델 | 자료와 조건 | 판정 수 | 오류 수 | 판정 한 번 시간 중앙값 | 판정 한 번 비용 중앙값 | 결과 파일 |
| --- | --- | --- | --- | --- | --- | --- |
| claude-sonnet-5-5 | 소셜 글, 운영 초안 | 133 | 0 | 7.7초 | $0.0178 | `translation-quality-evaluation/results/production-drafts-grades.claude-sonnet-5-5.csv` |
| claude-sonnet-5-5 | 소셜 글, opus-mt 번역 | 133 | 0 | 9.9초 | $0.0222 | `translation-quality-evaluation/results/opus-mt-tc-big-en-ko-grades.claude-sonnet-5-5.csv` |
| claude-sonnet-5-5 | 만화, 텍스트만 | 240 | 0 | 6.2초 | $0.0109 | `judge-detection.csv` |
| claude-sonnet-5-5 | 만화, 페이지 이미지 | 813 | 1 | 7.6초 | $0.0226 | `judge-detection.csv` |
| claude-sonnet-5-5 | 만화, 빈 이미지 | 240 | 0 | 7.8초 | $0.0195 | `judge-detection.csv` |
| claude-sonnet-5-5(2회차, 이름 대응표) | 만화, 페이지 이미지 | 812 | 0 | 7.2초 | $0.0223 | `judge-detection-r2.csv` |
| claude-sonnet-5-5(2회차, 이름 대응표) | 만화, 텍스트만 | 240 | 0 | 5.7초 | $0.0102 | `judge-detection-r2.csv` |
| Qwen3-VL-4B, 4비트 | 만화, 페이지 이미지 | 245 | 10 | 87.7초 | 없음(로컬 GPU) | `judge-detection.csv` |
| Qwen3-VL-4B, 4비트 | 만화, 텍스트만 | 269 | 59 | 25.0초 | 없음(로컬 GPU) | `judge-detection.csv` |

- 이미지를 넣은 Claude 판정은 텍스트만 넣은 판정보다 비용이 약 2배였다($0.0226과 $0.0109). 이미지 판정은 이름 대응표가 없는 1회차에서도 주요 이상 보정 탐지율을 29.2%에서 59.2%로 올렸다([`summary.md`](summary.md) 실험 A). 탐지율이 오른 만큼 비용도 두 배라, 이미지를 의심 페이지에만 넣으면 탐지를 덜 잃고 비용을 줄일 수 있다는 가설이 나온다. 의심 페이지 가설은 측정하지 않았다(보고서 8.2절 7번).
- 4비트 Qwen 판정은 돈이 들지 않지만 페이지 이미지 조건에서 한 번에 87.7초로 Claude의 약 12배였다. 형식에 맞는 답 651건 가운데 528건(81.1%)이 페이지 항목의 80% 이상을 한꺼번에 오류로 표시했다(`review-2026-12-06.md` 4절 표의 합계 줄).
- 사람 채점과의 일치(트랙 A1)는 아직 없어, 판정 시간과 비용 표는 값과 속도만 견준다.

## 근거

근거: 위 표의 결과 파일들과, 결과 파일을 만든 `judge_pages.py`, `grade_production_drafts.py`의 열 정의로 작성했습니다.
