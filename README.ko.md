[English](README.md) | **한국어**

# en-ko-mt-llm-judge

en-ko-mt-llm-judge는 영어를 한국어로 옮기는 기계 번역을, LLM이 번역 오류를 매기는 판정(LLM 판정)으로 평가해도 되는지 측정한 연구 두 편입니다. Mantle(이더리움 레이어 2 네트워크) 한국 팀을 위해 지은이가 만들고 운영한 번역 파이프라인의 소셜 글 초안과, 공식 한국어판과 페이지 그림이 있는 웹코믹을 다룹니다. 웹코믹 연구는 번역 방향을 한국어에서 영어로 바꿔서도 다시 측정했습니다.

- [기술 보고서 (PDF, v1.2)](en-ko-mt-llm-judge-technical-report.ko.pdf): 한국어
- [결과 보기 페이지](https://kyle-park-io.github.io/en-ko-mt-llm-judge/): 웹코믹 120페이지마다 그림, 엔진 번역, 판정 결과
- [데이터시트](docs/datasheet.md): 데이터의 출처와 라이선스

## 핵심 결과

LLM 판정을 사용할 수 있는지는 쓰임마다 달랐습니다. 같은 날 여러 번 판정하면 엔진과 단계의 큰 차이를 가르고 그림과 어긋난 대사를 사람 앞에 먼저 보일 수 있지만, 글 한 편을 사람 검수에 보낼지 정하는 데는 사용할 수 없었습니다.

- **엔진 비교**: 통과율은 주요 오류와 중대 오류가 없는 번역의 비율입니다. 운영 소셜 글(파이프라인이 번역한 Mantle 공식 X 글)에서, 운영 파이프라인이 쓴 번역 초안(운영 초안)과 예시 없는 번역 지시 하나로 다시 번역한 Claude 번역(제로샷 Claude)을 견주었습니다. 제로샷 Claude의 같은 번역을 2026-12-06과 12-08에 판정하자 통과율이 최대 32.3%p 달라져, 날이 다른 판정끼리 견주면 두 엔진의 순서가 뒤집혔습니다. 그래서 같은 날 세 번 판정한 통과율의 최솟값에서 최댓값까지가 두 엔진 사이에서 겹치지 않을 때만 차이로 보았습니다. 이 기준으로 제로샷 Claude(72.2\~76.7%)는 운영 초안(65.4\~68.4%)보다 높았습니다. opus-mt(1.5\~2.3%)는 같은 날 세 번 판정한 운영 초안, 규칙 기반 후처리를 건 운영 초안, 제로샷 Claude보다 낮았습니다.
- **단계의 효과**: 같은 날 세 번 판정에서, Claude가 제 번역의 오류를 먼저 찾고 고쳐 다시 쓰는 단계(오류 추정과 고쳐 쓰기, Translate-Estimate-Refine)는 평가에 사용한 운영 소셜 글(아래 결과 절의 표)을 제로샷 Claude로 번역한 글의 통과율을 세 번 판정의 범위 72.2\~76.7%에서, 세 번 판정이 모두 같은 값인 84.2%로 올렸습니다. 웹코믹을 번역할 때 대사와 함께 준 페이지 이미지는 통과율을 75.8\~78.3%에서 94.2\~96.7%로 올렸습니다. 다만 이 차이는 이름 용어집을 뺀 판정 프롬프트로 같은 날 세 번 판정한 값이고, 공식 번역의 이름 용어집을 넣은 판정 프롬프트에서는 페이지 이미지를 준 번역과 텍스트만 준 번역이 같은 60.8%였습니다. 판정 모델에 준 페이지 이미지는 그림과 어긋나게 고친 대사를 잡는 비율을 두 배로 올렸습니다.
- **사람 검수**: 판정은 운영 검수자가 운영 초안을 고쳐 쓴 경우와 그대로 승인한 경우를 가르지 못했습니다(검수자의 결정이 기록에 남은 운영 초안 84건, Fisher 정확 검정 *p* = 0.135). 지은이가 무작위로 뽑아 매긴 운영 초안 40건 가운데 합격으로 본 39건을 판정은 네 번(2026-12-03 한 번, 12-08 세 번) 판정했고, 판정마다 39건 가운데 8\~11건을 불합격으로 매겼습니다.
- **한계**: 판정 모델이 번역 모델과 같은 회사의 모델입니다. 사람 평가는 지은이 한 사람이 매겼고, 사람이 매긴 운영 초안 40건 가운데 불합격이 1건이라, 판정이 불합격 글을 얼마나 잡는지는 측정하지 못했습니다. 고쳐 쓴 번역과 웹코믹 번역은 사람 평가에 들지 않았습니다. 대사 한 줄을 그림과 어긋나게 일부러 고친 번역(열화 번역)은 `claude-opus-5-5`가 만들었고, 의도대로 그림과 어긋나는지는 사람이 확인하지 않았습니다.

그래서 LLM 판정은 같은 날 여러 번 판정해 엔진과 단계를 견주는 데와, 그림과 어긋난 대사를 사람 앞에 먼저 보이는 보조 검사에 사용하기를 권합니다. 검수를 줄이는 데 사용하기 전에는 사람이 불합격으로 보는 글까지 넣어 사람 평가를 넓혀야 합니다.

<p align="center"><img src="docs/figures/same-day-pass-rate.svg" alt="번역 시스템마다 같은 날 세 번 판정한 통과율과 2026-12-08 전 판정의 통과율을 그린 점 그림" width="644"></p>

운영 소셜 글에서 번역 시스템마다 MQM 통과율. 속이 찬 파란 점은 2026-12-08에 같은 판정으로 세 번 매긴 통과율이고, 속이 빈 회색 점은 2026-12-08 전에 매긴 판정의 통과율입니다.

## 용어

| 용어 | 뜻 |
| --- | --- |
| LLM 판정 | `claude-sonnet-5-5`가 GEMBA-MQM 프롬프트(Kocmi와 Federmann 2023, [arXiv 2310.13988](https://arxiv.org/abs/2310.13988))로 번역의 오류와 심각도를 매기는 판정. 결과 파일과 코드의 키는 `judge`입니다 |
| 주요 오류와 중대 오류 | MQM의 major와 critical 오류. 합격은 둘 다 없는 번역입니다. 키는 `major`, `critical`입니다 |
| 통과율 | 합격한 번역의 비율 |
| 운영 초안 | 운영 파이프라인이 번역 메모리에서 고른 예시를 넣은 프롬프트로 Claude Code가 쓴 초안 |
| 자동 교정 단계 | 검수자가 승인한 번역 가운데 원문과 티커, 해시태그, 멘션이 겹치는 것이 있는 초안을, 겹친 승인된 번역에 맞춰 한 번 더 다듬는 운영 단계(`translate:align`) |
| 제로샷 Claude | 운영 프롬프트 대신 예시 없는 번역 지시 하나로 `claude-opus-5-5`가 다시 번역한 글. 코드와 번역 파일의 키는 `claude-opus-5-5-zeroshot`입니다 |
| 오류 추정과 고쳐 쓰기 | Claude가 제 번역의 오류를 먼저 찾고, 찾은 오류를 고쳐 다시 쓰는 단계(Translate-Estimate-Refine, Feng 외 2024, [arXiv 2402.16379](https://arxiv.org/abs/2402.16379)) |
| 규칙 기반 후처리 | 링크를 한국 계정 글로 바꾸는 대응표, 용어집, 고정 문구를 초안에 거는 코드 단계 |
| 1회차, 2회차, 3회차 판정 | 웹코믹 판정 프롬프트의 세 버전. 1회차에는 이름 용어집이 없고, 2회차에는 같은 에피소드의 공식 번역에서 뽑은 이름 용어집(정답 용어집)이 들었고, 3회차에서는 정답 용어집을 뺐습니다. 같은 날 세 번 판정은 3회차 판정으로 했습니다. 결과 파일의 키는 `claude`(1회차), `claude-r2`, `claude-r3`입니다 |
| 열화 번역 | 공식 한국어 번역에서 대사 하나를 그림과 어긋나게 고친 번역. `claude-opus-5-5`가 만들었습니다. 키는 `degraded`입니다 |
| 보정 탐지율 | 열화 페이지 가운데, 열화 번역의 고친 대사에 주요 오류나 중대 오류를 달고 공식 번역의 같은 대사에는 그런 오류를 달지 않은 페이지의 비율 |

## 결과

### 운영 소셜 글(영어 글을 한국어로)

평가한 글은 원문 게시일 2026-08-20\~12-02(UTC)의 Mantle 공식 X 글 가운데 [데이터시트](docs/datasheet.md) 3절의 차례로 고른 글 전체로, 133건입니다. 처음 분석의 코드가 공백만 바뀐 수정을 걸러 내면서, 검수자가 첫 초안을 그대로 승인한 43건(2026-08-19\~10-07)도 함께 걸러 133건에서 빠졌습니다.

chrF와 COMET의 참조는 검수 기록이 있는 41건에서는 사람이 마지막으로 저장한 번역문이고, 검수 기록이 없는 92건에서는 첫 초안입니다. 두 경우 모두 규칙 기반 후처리를 건 글입니다. 검수자가 고쳐 쓰지 않은 117건은 참조가 운영 초안이거나, 운영 파이프라인의 자동 교정 단계(규칙 기반 후처리와 다른 단계로, 검수자가 승인한 번역에 맞춰 초안을 다듬습니다)를 거친 운영 초안이라, 운영 초안의 chrF와 COMET은 처음부터 높습니다. 위반 글은 채널 기준 검사 다섯 가지 가운데 하나라도 걸린 글 수입니다.

- 뒤에 로마자 이름이 붙은 `Mantle`
- '맨틀' 뒤에 로마자로 남은 이름
- “레이어 1”로 풀어 쓰지 않은 `L1`과 `L2`
- 채널이 쓰는 “확인해보세요” 대신 “확인할 수 있습니다” 꼴로 쓴 안내 문구
- 한국 계정 글이 있는데 바꾸지 않은 본 계정 링크

통과율은 2026-12-08에 같은 판정으로 행마다 세 번 측정한 값의 범위입니다.

| 시스템 | chrF | COMET | 위반 글 | MQM 통과율(같은 날 세 번) |
| --- | --- | --- | --- | --- |
| 운영 초안 | 97.50 | 0.9232 | 51 | 65.4\~68.4% |
| 운영 초안 + 규칙 기반 후처리 | 98.91 | 0.9259 | 14 | 62.4\~68.4% |
| 제로샷 Claude(`claude-opus-5-5`) | 69.57 | 0.8784 | 43 | 72.2\~76.7% |
| 제로샷 Claude + 오류 추정과 고쳐 쓰기 | 측정값 없음 | 측정값 없음 | 측정값 없음 | 84.2%(세 번 모두) |
| 제로샷 Claude + 규칙 기반 후처리 | 70.58 | 0.8796 | 16 | 채점하지 않음 |
| opus-mt(`opus-mt-tc-big-en-ko`) | 54.68 | 0.7644 | 31 | 1.5\~2.3% |
| opus-mt + 규칙 기반 후처리 | 55.24 | 0.7644 | 9 | 채점하지 않음 |

- 같은 번역을 다른 날 판정하자 통과율이 움직였습니다. 제로샷 Claude는 2026-12-06에 44.4%, 12-08에 72.2\~76.7%였습니다. 그래서 날이 다른 판정으로는 운영 초안(12-03 79.7%)이 제로샷 Claude보다 높았지만, 같은 날 판정으로는 순서가 뒤집혔습니다.
- 규칙 기반 후처리는 위반 글을 줄였지만, 판정 통과율은 운영 초안과 차이가 나지 않았습니다.
- 오류 추정과 고쳐 쓰기 단계를 더한 번역은 제로샷 Claude보다 세 번 모두 통과율이 높았습니다(McNemar 정확 검정 *p* = 0.027, 0.002, 0.041). 고쳐 쓴 번역은 사람 평가에 들지 않았습니다.
- 지은이는 어느 번역인지와 LLM 판정을 가린 채 60건을 매겼습니다. opus-mt 20건은 사람과 판정이 모두 불합격으로 매겼습니다. 운영 초안 40건 가운데 사람은 39건을 합격으로 보았고, 판정과 합격 여부가 같은 글은 2026-12-03 판정에서 77.5%, 2026-12-08 세 판정에서 70.0\~72.5%였습니다.
- 파이프라인의 계보 기록에 검수자의 결정이 남은 운영 초안은 84건입니다(2026-10-08 UTC 전, 그대로 승인한 글 68건, 고쳐 쓴 글 16건). 2026-12-07 판정에서 승인한 글의 72.1%와 고쳐 쓴 글의 50.0%가 합격해, 두 묶음이 유의하게 갈리지 않았습니다(Fisher 정확 검정 *p* = 0.135). 84건 가운데 41건의 결과를 본 뒤, 나머지 43건을 판정하기 전에 커밋해 둔 예측과 같은 결과입니다.
- 결과를 본 뒤 나눈 사후 분석에서는, 판정 통과율이 검수 결정보다 자동 교정 단계를 거쳤는지에 따라 더 크게 갈렸습니다(첫 초안 80.8%, 자동 교정본 46.9%, *p* = 0.002).

출처: [`engine-comparison.md`](studies/translation-quality-evaluation/results/engine-comparison.md), [`same-day-spread.md`](studies/translation-quality-evaluation/results/same-day-spread.md), [`refine-step4.md`](studies/translation-quality-evaluation/results/refine-step4.md), [`production-drafts-grading.md`](studies/translation-quality-evaluation/results/production-drafts-grading.md), [`human-grading.csv`](studies/translation-quality-evaluation/results/human-grading.csv), [`human-vs-same-day-judge.csv`](studies/translation-quality-evaluation/results/human-vs-same-day-judge.csv)

### 웹코믹(Pepper&Carrot, 공식 한국어판을 참조로)

두 언어 모두 글이 있는 페이지에서 크레딧 페이지를 뺀 177페이지 가운데, 에피소드마다 고르게 뽑은 120페이지입니다([데이터시트](docs/datasheet.md) 2절). 회차는 판정 프롬프트의 버전입니다. 1회차에는 이름 용어집이 없고, 2회차에는 같은 에피소드의 정답 이름 용어집이 들었고, 3회차에서는 정답 용어집을 뺐습니다. 2회차 판정 열은 한 번 판정한 통과율이고 괄호는 95% Wilson 신뢰구간입니다. 3회차 판정 열은 2026-12-08에 세 번 판정한 범위입니다.

페이지마다 영어판 그림, 대사와 엔진 번역, 자동 평가 점수, 열화 번역을 판정한 결과를 한 화면에서 보려면 [결과 보기 페이지](https://kyle-park-io.github.io/en-ko-mt-llm-judge/)를 엽니다. 페이지를 만드는 코드는 `studies/comic-image-translation/viewer/`에 있습니다.

| 엔진과 입력 | 페이지 | 2회차 판정 통과율 | 3회차 판정 세 번 | chrF |
| --- | --- | --- | --- | --- |
| Claude, 텍스트만 | 120 | 60.8%(51.9\~69.1%) | 75.8\~78.3% | 29.25 |
| Claude, 페이지 이미지 | 120 | 60.8%(51.9\~69.1%) | 94.2\~96.7% | 27.81 |
| Claude, 텍스트와 앞 에피소드에서 만든 이름 용어집 | 120 | 87.5%(80.4\~92.3%) | 80.0\~80.8% | 30.67 |
| Claude, 텍스트와 같은 에피소드의 이름 용어집 | 120 | 93.3%(87.4\~96.6%) | 79.2\~80.0% | 31.54 |
| Claude, 페이지 이미지와 같은 에피소드의 이름 용어집 | 119 | 99.2%(95.4\~99.9%) | 92.4\~95.8% | 29.75 |
| Qwen3-VL-4B 4비트, 텍스트만 | 108 | 15.7%(10.1\~23.8%) | 매기지 않음 | 17.78 |
| Qwen3-VL-4B 4비트, 페이지 이미지 | 104 | 14.4%(8.9\~22.4%) | 매기지 않음 | 17.58 |
| opus-mt | 120 | 8.3%(4.6\~14.7%) | 6.7\~7.5% | 18.9 |

- 이름 용어집(앞 에피소드 용어집과 같은 에피소드 용어집)을 준 번역은 2회차 판정에서 통과율이 크게 올랐습니다. 3회차 판정에서는 텍스트만 준 번역보다 120페이지 가운데 1\~6페이지 더 합격하는 데 그쳤고, 같은 페이지를 짝지은 McNemar 검정은 세 번 모두 유의하지 않았습니다. 그래서 2회차 판정에서 오른 몫의 대부분은 판정이 정답 용어집을 아는 데서 왔다고 해석합니다.
- 번역에 준 페이지 이미지는 3회차 판정 세 번 모두 텍스트만 준 번역보다 통과율이 높았습니다(McNemar 세 번 모두 *p* < 0.001). 3회차 판정은 사람이 옮긴 공식 번역의 31.7\~35.8%도 불합격으로 매겼고, 어느 판정이 사람과 맞는지는 측정하지 않았습니다. 공식 번역의 통과율이 미리 정한 기준 70%에 못 미쳐, 3회차 판정은 주 판정으로 쓰지 않고 2회차 판정과 함께 읽습니다(`studies/comic-image-translation/results/r3-three-runs.md` 3절).
- 대사 하나를 그림과 어긋나게 고친 열화 번역을 만들어 판정이 고친 대사를 잡는지 측정했습니다. 2회차 판정에 페이지 이미지를 함께 주자, 공식 번역의 같은 대사에는 주요 오류나 중대 오류를 달지 않으면서 고친 대사에 그런 오류를 단 비율(보정 탐지율)이 22.5%(텍스트만)에서 45.0%로 올랐습니다(McNemar *p* < 0.0001). 공식 번역에 단 거짓 경보는 이미지를 준 판정에서 20.0%였습니다.
- 열화 번역이 영어만 보면 맞고 그림과는 어긋나는지를 4비트 Qwen3-VL-4B로 확인했습니다. 형식에 맞게 답한 113건 가운데 두 조건을 모두 만족한 열화는 0건이었고, 사람은 확인하지 않았습니다.

출처: [`summary.md`](studies/comic-image-translation/results/summary.md), [`b1-prior-names.md`](studies/comic-image-translation/results/b1-prior-names.md), [`r3-three-runs.md`](studies/comic-image-translation/results/r3-three-runs.md)

### WIPO 웹툰(『Let's Draw a Dream』)

두 번째 작품으로 WIPO 웹툰 20페이지를 판정했습니다. WIPO 웹툰에는 이름 용어집이 없어, 이름 용어집이 없는 1회차 판정 프롬프트를 사용했습니다. 페이지 이미지와 함께 넣어 번역한 결과의 통과율은 90.0%(18/20), 텍스트만 넣어 번역한 결과는 75.0%(15/20)였습니다. 같은 페이지를 짝지은 McNemar 정확 검정은 *p* = 0.25라 20페이지로는 차이를 가르지 못했습니다. 한국어판이 원작일 수 있어, 번역 방향이 거꾸로일 수 있습니다.

출처: [`wipo-judge.md`](studies/comic-image-translation/results/wipo-judge.md), [`wipo-scores.md`](studies/comic-image-translation/results/wipo-scores.md), [`wipo-eye-check.md`](studies/comic-image-translation/results/wipo-eye-check.md)

### 한국어에서 영어 방향

공식 한국어판을 원문으로, 공식 영어판을 참조로 같은 120페이지를 다시 측정했습니다(2026-12-09). 번역에 준 페이지 이미지는 3회차 판정 세 번 모두 통과율이 93.3\~94.2%로 텍스트만 준 번역(85.0\~87.5%)보다 높았지만, 대응표본 검정은 세 번 가운데 한 번만 *p* < 0.05였습니다. 판정에 준 페이지 이미지는 1회차 판정에서 보정 탐지율을 31.9%에서 55.5%로 올렸습니다(McNemar *p* < 0.0001).

출처: [`ko-en/summary.md`](studies/comic-image-translation/results/ko-en/summary.md)

## 리포지토리 구조

| 경로 | 설명 |
| --- | --- |
| `en-ko-mt-llm-judge-technical-report.ko.pdf` | 한국어 기술 보고서 PDF(v1.2) |
| `docs/datasheet.md` | 평가 데이터의 출처, 구성, 수집 과정, 라이선스 |
| `docs/sources.md` | 보고서의 용어와 표 열 이름마다 원문 낱말과 한국어 표기의 출처 |
| `docs/figures/` | 결과 그림(SVG) |
| `model-decisions.md` | 단계마다 견준 모델 후보, 측정값, 비용, 고른 안 |
| `src/translation_pipeline/` | 판정 프롬프트(`grading.py`)와 Claude Code CLI 호출(`claude_cli.py`) 같은, 두 연구가 함께 사용하는 코드 |
| `studies/translation-quality-evaluation/` | 운영 소셜 글 연구의 코드와 집계 결과(`results/`) |
| `studies/comic-image-translation/` | 웹코믹 연구의 페이지(`cases/`), 코드, 결과(`results/`), 결과 보기 페이지를 만드는 코드(`viewer/`) |
| `tests/` | 코드의 시험 |

## 요구 사항

- Python 3.12와 [uv](https://docs.astral.sh/uv/) 0.13.12이고, 둘 다 `pyproject.toml`에 고정했습니다. `unbabel-comet` 2.2.7이 휠로 설치되는 Python 버전이 3.12뿐이기 때문입니다.
- `uv sync`는 약 5.7GB(PyTorch, Transformers, COMET)를 설치합니다. COMET 모델 `Unbabel/wmt22-comet-da`가 2.2GB, `Helsinki-NLP/opus-mt-tc-big-en-ko`가 403MB를 더합니다.
- 측정한 컴퓨터는 WSL2의 NVIDIA GTX 1660 SUPER(6GB) 데스크탑입니다. GTX 1660 SUPER에서 opus-mt는 133건을 81초에 번역했습니다.
- Claude 엔진과 판정은 구독의 Claude Code CLI(`claude -p`)로 실행하고, API 키는 읽지 않습니다. CLI 버전과 CLI가 함께 보내는 시스템 프롬프트는 고정하지 못하고 샘플링 온도는 CLI에 넘기지 않아(`src/translation_pipeline/claude_cli.py`, 운영 소셜 글 판정은 `studies/translation-quality-evaluation/grade_production_drafts.py`의 `CLAUDE_ARGS`), 다시 실행한 판정의 통과율은 결과 표에 적은 같은 날 세 번 판정의 최솟값에서 최댓값까지와 견줍니다.

## 결과 재현

공개한 파일만으로 실행되는 명령입니다. 모델을 부르지 않고 커밋된 CSV에서 결과 표를 다시 만듭니다.

```bash
uv run python studies/comic-image-translation/summarize.py      # 웹코믹 표의 2회차 판정 열과 chrF → results/summary.md
uv run python studies/comic-image-translation/r3_summary.py     # 웹코믹 표의 3회차 판정 세 번 열 (출력만)
uv run python studies/comic-image-translation/c2_summary.py     # 한국어에서 영어 방향 → results/ko-en/summary.md
```

운영 소셜 글의 원문과 글별 판정은 운영 계정의 자료라 공개하지 않고, 집계 표와 집계 값을 만든 코드를 공개합니다. 아래 명령은 원문이 든 git 밖 `.work/` 폴더와 공개하지 않은 채널 규칙 파일(`studies/translation-quality-evaluation/rules/`)이 있어야 실행됩니다.

```bash
uv run python studies/translation-quality-evaluation/score_translations.py   # 운영 소셜 글 표의 chrF, COMET, 위반 글
uv run python studies/translation-quality-evaluation/measure_standard.py     # 초안, 후처리를 건 초안, 사람이 올린 글의 채널 기준 위반
```

- 커밋된 `summary.md`는 판정 파일 다섯 개(`judge-detection-r2-prior.csv`, `-r2-prior-new.csv`, `-r2-seed.csv`, `-r3.csv`, `-r3-seed.csv`)를 커밋하기 전에 만든 파일이라, `summarize.py`를 다시 실행하면 표에 행이 더해집니다. 2회차 판정의 앞 에피소드 용어집 행, 새 이름 표기를 더한 행(`claude-text-prior-new`), SEED 두 행(`seed-base`, `seed-lora`), 3회차 판정 첫 실행의 행입니다. 앞 에피소드 용어집 행의 chrF(30.67)는 지금 `b1-prior-names.md`에만 있습니다.
- 미세 조정한 LoRA 어댑터는 넣지 않아, 학습 뒤 번역을 다시 만들려면 `finetune_seed.py`로 다시 학습해야 합니다.
- 운영 소셜 글 133건을 한 번 판정하는 데 CLI가 알려 준 API 환산 비용은 2.66\~3.14달러였습니다(2026-12-03과 2026-12-07).

## 사용한 모델

연구가 부르거나 읽는 외부 모델입니다. 학습은 HyperCLOVAX-SEED-Text-Instruct-1.5B에 LoRA 어댑터를 붙인 시험 하나입니다.

| 모델 | 맡은 일 | 라이선스 |
| --- | --- | --- |
| `claude-opus-5-5` | 2026-10-08부터의 운영 초안, 제로샷 Claude, 오류 추정과 고쳐 쓰기, 웹코믹 번역, 열화 번역 만들기 | Anthropic 상용 약관 |
| `claude-sonnet-5-5` | LLM 판정, 말풍선 읽기(광학 문자 인식), WIPO 페이지 읽기 | Anthropic 상용 약관 |
| [`Helsinki-NLP/opus-mt-tc-big-en-ko`](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-ko) | 오픈 번역 엔진 | CC-BY-4.0 |
| [`Qwen/Qwen3-VL-4B-Instruct`](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) | 웹코믹 번역, 말풍선 읽기, 판정, 열화 확인에 사용한 오픈 비전 언어 모델(4비트) | Apache-2.0 |
| [`naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B`](https://huggingface.co/naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B) | 웹코믹 번역의 미세 조정 시험(4비트, LoRA) | [`hyperclovax-seed`](https://huggingface.co/naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B/blob/main/LICENSE) |
| [`PaddlePaddle/PP-OCRv5_server_det`](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_det), [`PP-OCRv5_server_rec`](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_rec) | 말풍선 읽기 | Apache-2.0 |
| [`florence-community/Florence-2-large`](https://huggingface.co/florence-community/Florence-2-large)(`microsoft/Florence-2-large`를 transformers 형식으로 옮긴 공식 저장소) | 말풍선 읽기 | MIT |
| [`Unbabel/wmt22-comet-da`](https://huggingface.co/Unbabel/wmt22-comet-da) | COMET 지표 | Apache-2.0 |

2026-10-08 전의 운영 초안은 운영자가 Claude Code에 설정해 둔 모델이 썼습니다. 2026-10-08에 운영 리포지토리가 모델을 고정한 커밋은 운영자의 설정을 `claude-opus-5-5[1m]`으로 옮겨 적었습니다([`[1m]`](https://code.claude.com/docs/en/model-config)은 100만 토큰 맥락 창을 고르는 접미사입니다). 2026-08-19까지 거슬러 올라간 초안이 같은 설정이었는지는 확인하지 못했습니다.

## 라이선스와 인용

코드는 MIT이고, 결과와 표와 엔진 번역은 CC-BY-4.0입니다. WIPO 웹툰 파일은 CC-BY-3.0-IGO입니다. 경로는 `studies/comic-image-translation/cases/wipo/`, `studies/comic-image-translation/results/`와 `studies/comic-image-translation/results/ko-en/` 아래의 `wipo-*` 파일과 `translations-wipo/` 폴더입니다. `REUSE.toml`에 경로마다 SPDX 식별자를 적었습니다([REUSE](https://reuse.software/)).

웹코믹 페이지는 David Revoy의 Pepper&Carrot(CC BY 4.0)과 WIPO 웹툰 『Let's Draw a Dream』(CC BY 3.0 IGO)이고, 저작자표시는 [`studies/comic-image-translation/cases/README.md`](studies/comic-image-translation/cases/README.md)에 있습니다.

지은이는 Jungho Park입니다. en-ko-mt-llm-judge는 개발을 진행하는 비공개 정본 리포지토리에서 내보낸 묶음입니다. 인용은 `CITATION.cff`를 사용합니다(GitHub에는 “Cite this repository”로 보입니다).
