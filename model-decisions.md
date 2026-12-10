# 모델과 서비스 결정 표

> 상태: 초안(요청자가 2026-12-09 칸 여덟 개와 행 일곱 개를 권장안대로 골랐습니다)
> 날짜: 2026-12-09
> 계획: `../PLAN.md` 8절 5b 행, `../../../docs/program/PLAN.md` 4절 D3

모델과 서비스 결정 표는 웹툰 번역 흐름의 단계마다 견준 모델과 서비스, 측정값, 비용, 라이선스, 고른 안을 한 줄로 모은 것입니다. 받는 사람은 공개 리포지토리 README의 결과 표에서 넘어온 서류 심사자와 1차 면접관이고, 두 사람은 결정 표에서 결정마다 무엇을 견줬고 어느 안을 왜 골랐는지를 찾습니다. 꼴은 [Design Docs at Google](https://www.industrialempathy.com/posts/design-docs-at-google/)의 Alternatives considered이고, 칸은 연구 계획 8절 5b 행이 정한 다섯(견준 후보, 측정값, 비용, 라이선스, 강점과 약점)에 고른 안과 근거 파일을 더했습니다. 숫자는 결정 표에 새로 쓰지 않고 근거 파일의 값을 옮깁니다.

## 칸 이름(안)

아래 표는 결정 표에 둘 칸 여덟 개와 칸마다 담을 것, 칸을 정한 문서입니다.

| 칸 | 담는 것 | 칸을 정한 문서 |
| --- | --- | --- |
| 단계 | 웹툰 번역 흐름에서 후보를 견주어 결정을 내린 자리 | 보고서 표 14의 단계를 견준 결정마다 나눈 이름(사람 검수는 후보를 견준 단계가 아니라 넣지 않았습니다) |
| 견준 후보 | 같은 자료로 측정한 모델, 서비스, 설정 | 연구 계획 8절 5b 행 |
| 측정값 | 고른 안과 다른 후보의 대표 값 하나씩(통과율, CER, 탐지율) | 연구 계획 8절 5b 행 |
| 비용 | 한 번 실행의 시간과 API 환산 비용, 로컬 GPU면 장치 이름 | 연구 계획 8절 5b 행, 트랙 A2 |
| 라이선스 | 모델과 서비스의 라이선스나 이용 조건(SPDX 식별자가 있으면 식별자) | 연구 계획 8절 5b 행 |
| 강점과 약점 | 측정에서 드러난 것만 | 연구 계획 8절 5b 행 |
| 고른 안 | 연구에서 고른 안과 고른 안을 쓰는 조건 | Design Docs의 Alternatives considered |
| 근거 파일 | 숫자를 옮겨 온 결과 파일 | 연구 계획 8절 5b 행 |

## 단계마다의 결정

표의 측정값은 근거 파일과 보고서(출처 대조를 거친 버전 0.6)의 값을 옮긴 것이고, 통과율은 치명 오류와 주요 오류가 없는 글이나 페이지의 비율입니다. 같은 날 세 번 판정한 값은 범위로 적었습니다. 비용은 구독의 `claude -p`가 알린 API 환산 값이라 실제로 나간 돈은 0이고(결정 0003), 오픈 모델은 데스크탑 GTX 1660 SUPER 6GB에서 실행했습니다. 라이선스는 2026-12-09에 오픈 모델은 Hugging Face 모델 카드의 라이선스 칸에서, Claude는 [Anthropic Commercial Terms of Service](https://www.anthropic.com/legal/commercial-terms)에서, Gemini는 [Gemini API Additional Terms of Service](https://ai.google.dev/gemini-api/terms)에서 확인했습니다. Claude는 말풍선 글 읽기와 판정에 `claude-sonnet-5-5`를, 연구가 직접 부른 번역(제로샷 Claude, 웹코믹 번역)과 고쳐 쓰기에 `claude-opus-5-5`를 썼습니다. 운영 초안은 2026-10-08부터 `claude-opus-5-5`이고 2026-10-08 전에는 운영자의 Claude Code 설정을 따랐습니다(공개 README 「사용한 모델」 표). 경로 없이 적은 근거 파일은 `studies/translation-quality-evaluation/results/`에 있습니다.

| 단계 | 견준 후보 | 측정값 | 비용 | 라이선스 | 강점과 약점 | 고른 안 | 근거 파일 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 말풍선 글 읽기 | Claude, Qwen3-VL-4B 4비트, Florence-2-large, PP-OCRv5 | 읽는 차례를 넣은 CER 평균 Claude 0.291, Qwen 0.285(111페이지), Florence 0.418, PP-OCRv5 0.414. 차례를 뺀 CER은 Claude 0.191, Qwen 0.298 | 페이지당 시간 중앙값 Claude 6.3초, Qwen 51.9초, Florence 15.6초, PP-OCRv5 18.6초(CPU) | Claude는 Anthropic Commercial Terms, Qwen3-VL-4B-Instruct Apache-2.0, Florence-2-large MIT, PP-OCRv5 Apache-2.0 | Qwen은 차례를 넣은 CER이 Claude와 비슷하지만 9페이지에서 형식에 맞는 답을 내지 못했고 8배 느렸습니다. Florence와 PP-OCRv5는 CER이 0.4를 넘었습니다 | Claude. 원고를 회사 밖으로 보내지 않아야 하면 더 큰 오픈 모델과 미세 조정을 먼저 측정할 단계 | 보고서 표 11, 표 D5, `studies/comic-image-translation/results/summary.md` |
| 번역 엔진(운영 소셜 글) | 운영 초안, 제로샷 Claude, opus-mt(`opus-mt-tc-big-en-ko`) | 2026-12-08 같은 날 세 번 판정한 통과율 운영 초안 65.4\~68.4%, 제로샷 Claude 72.2\~76.7%, opus-mt 1.5\~2.3%. COMET 운영 초안 0.9232, 제로샷 Claude 0.8784, opus-mt 0.7644 | 제로샷 Claude 133건의 API 환산 비용 합 2.26달러(`.work/translations/claude-opus-5-5-zeroshot.jsonl`의 `cost_usd` 합, 2026-12-09에 더함). 운영 초안의 비용은 리포지토리에 기록이 없고, opus-mt는 로컬 실행 | Claude는 Anthropic Commercial Terms, opus-mt CC-BY-4.0 | opus-mt는 Claude 세 행과 범위가 겹치지 않게 낮았고 사람 평가 20건도 모두 불합격이었습니다. 운영 초안과 제로샷 Claude의 순서는 판정한 날에 따라 뒤집혔습니다 | Claude. 두 Claude 번역 사이의 순서는 정하지 않았습니다 | `engine-comparison.md`, `same-day-spread.md`, 보고서 그림 3, 표 6 |
| 번역 엔진(웹코믹) | Claude 텍스트, Claude 페이지 이미지, Qwen3-VL-4B 4비트 텍스트와 이미지, opus-mt와 규칙으로 거른 재번역, HyperCLOVAX-SEED-Text-Instruct-1.5B 미세 조정 | 정답 대응표를 뺀 3회차 판정 세 번의 통과율 Claude 텍스트 75.8\~78.3%, Claude 페이지 이미지 94.2\~96.7%. Qwen은 2회차 판정 14.4\~15.7%. 규칙으로 거른 opus-mt는 98페이지(81.7%)를 Claude로 다시 보냈습니다. 미세 조정은 31페이지에서 학습 전 0.0%, 학습 뒤 12.9\~16.1%(McNemar *p* 0.063\~0.13) | 페이지당 API 환산 비용 중앙값 Claude 텍스트 $0.0094, 페이지 이미지 $0.0374. 미세 조정은 GPU 최대 2.37GiB, 788초 | Claude는 Anthropic Commercial Terms, Qwen3-VL-4B-Instruct Apache-2.0, opus-mt CC-BY-4.0, HyperCLOVAX-SEED는 `hyperclovax-seed`(모델 카드의 라이선스 칸) | 페이지 이미지는 이미지 비용이 약 4배지만 세 번 모두 통과율을 올렸습니다(*p* < 0.001). 오픈 모델 셋은 쓸 수 있는 통과율에 못 미쳤습니다 | Claude에 페이지 이미지를 함께 주는 번역 | 보고서 표 8, 그림 6, 4.2.1절, 4.4절 |
| 번역에 더하는 단계 | 오류 추정과 고쳐 쓰기, 앞 에피소드 이름 대응표, 페이지 이미지 | 고쳐 쓰기는 같은 날 세 번 84.2%(제로샷 Claude 72.2\~76.7%, McNemar *p* 0.002\~0.041). 앞 에피소드 대응표는 3회차 판정에서 텍스트만과 1\~6페이지 차이(*p* 0.15\~0.77). 페이지 이미지는 위 행 | 추정과 고쳐 쓰기 266회의 API 환산 비용 3.35달러. 대응표는 페이지당 $0.0094에서 $0.0098 | 모두 Claude(Anthropic Commercial Terms) | 고쳐 쓰기는 오역을 73개에서 42개로 줄였지만 판정도 같은 회사 모델이라 판정이 보기에 나아진 몫입니다. 대응표의 효과는 판정 지시문에 정답 대응표가 들었을 때만 컸습니다 | 고쳐 쓰기를 채택하고, 이름 대응표는 줄이기로 정했습니다 | `refine-step4.md`, `studies/comic-image-translation/results/b1-prior-names.md`, 보고서 표 9 |
| 규칙 기반 후처리 | 규칙 기반 후처리 있음과 없음(엔진 셋) | 채널 기준 위반 글 운영 초안 51건에서 14건, 제로샷 Claude 43건에서 16건, opus-mt 31건에서 9건. 운영 초안에 건 뒤 같은 날 세 번 통과율 62.4\~68.4% | 모델 호출 없는 후처리 | 리포지토리의 코드(MIT) | 엔진과 상관없이 위반 글을 줄였지만, 규칙이 다섯 검사와 같은 기준을 겨냥해 예상된 결과입니다. 판정 통과율은 올리지 않았습니다 | 엔진을 바꿔도 그대로 거는 후처리 | `rules-layer.md`, 보고서 4.2.1절, 그림 5 |
| 판정 모델 | `claude-sonnet-5-5`, Qwen3-VL-4B 4비트, `gemini-4-hydrogen`(교차 확인 7건) | Claude 판정과 사람 평가 60건의 일치율 80.0\~85.0%, 운영 초안 40건만 70.0\~77.5%. Gemini 교차 확인은 7건 모두 Claude와 같은 판정. Qwen은 형식에 맞춘 답 651건 가운데 528건(81.1%)이 항목의 80% 이상을 오류로 표시 | 판정 한 번 시간 중앙값 Claude 5.7\~9.9초($0.0102\~$0.0226), Qwen 25.0\~87.7초(로컬 GPU) | Claude는 Anthropic Commercial Terms, Qwen3-VL-4B-Instruct Apache-2.0, Gemini는 Gemini API Additional Terms | Claude는 큰 엔진 차이를 사람과 같은 방향으로 갈랐지만 같은 번역을 다른 날 매기면 통과율이 최대 32.3%p 움직였고, 검수자가 고쳐 쓴 글을 가르지 못했습니다(*p* = 0.135) | Claude를 같은 날 세 번 판정해 범위로 읽고, 글 한 편의 검수 여부에는 쓰지 않는 판정 | `studies/comic-image-translation/results/judge-cost.md`, `production-drafts-grading.md`, `human-grading.csv`, 보고서 표 6 |
| 검사 단계의 이미지 판정 | 텍스트만, 페이지 이미지, 빈 이미지(Claude 1회차와 2회차), Qwen3-VL-4B 4비트 | 보정 탐지율 Claude 1회차 29.2%에서 59.2%, 2회차 22.5%에서 45.0%(*p* < 0.0001). 빈 이미지는 텍스트만과 차이 없음(*p* = 0.5811). Qwen은 오르지 않음(*p* = 0.4240) | 이미지를 넣은 Claude 판정은 텍스트만의 약 2배($0.0226과 $0.0109) | Claude는 Anthropic Commercial Terms, Qwen3-VL-4B-Instruct Apache-2.0 | 그림과 어긋난 대사를 잡는 비율이 두 배가 됐지만 공식 번역에도 거짓양성 20.0\~44.2%가 붙었습니다 | 그림과 어긋난 대사를 사람 검수 앞에 먼저 보이는 보조 검사에 Claude 이미지 판정 | 보고서 4.3절, 표 10, `studies/comic-image-translation/results/summary.md` |

## 표에 넣지 않은 후보

받기만 하고 실행하지 않은 MADLAD-400-3B(`docs/tasks.md` 2026-12-08 미룸)는 측정값이 없어 행에 넣지 않았습니다. 트랙 E의 학습된 지표(CometKiwi, MetricX-24)는 지원 마감 뒤로 미뤘습니다.
