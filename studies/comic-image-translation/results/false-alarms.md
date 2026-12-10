# 공식 번역에 붙은 주요 오류의 원인

> 날짜: 2026-12-04
> 판정 모델: `claude-sonnet-5-5`(구독의 `claude -p`), 실험 A의 공식 번역 판정 360줄(120페이지 × 조건 3), 2회차 판정 360줄
> 결과 파일: [`false-alarms.csv`](false-alarms.csv)(1회차 표본 30개와 두 판정자의 갈래), [`false-alarms-r2.csv`](false-alarms-r2.csv)(2회차 표본), [`summary.md`](summary.md)(우연 기준선과 보정 탐지율, `claude`와 `claude-r2` 줄)

실험 A에서 판정 모델은 사람이 낸 공식 한국어 번역에도 페이지의 44.2\~53.3%에 주요 오류를 달았습니다. 공식 번역에 붙은 주요 오류가 진짜 번역 오류인지 확인한 결과입니다. 표본 30개 가운데 진짜 오류는 7개(23.3%)였습니다. 18개(60.0%)는 실험 A의 설정에서 나온 거짓양성이었습니다. 하나는 이름과 화폐를 한국 독자에 맞게 바꾼 현지화이고, 다른 하나는 영어와 한국어 항목의 번호가 어긋난 경우입니다. 두 거짓양성을 걷어 내도 “이미지를 보면 열화를 더 찾는다”는 실험 A의 결론은 그대로입니다. 공식 번역에서 이미 걸린 항목을 빼고 센 주요 오류 탐지율은 텍스트만 줄 때 29.2%, 이미지를 함께 줄 때 59.2%였습니다(McNemar b=4, c=40). 판정 프롬프트에 이름 대응표를 넣은 2회차(7절)는 공식 번역 거짓양성을 44.2\~53.3%에서 17.5\~21.7%로 줄였고, 보정 탐지율은 22.5% 대 45.0%로 이미지 효과가 그대로였습니다.

## 1. 측정하는 법

- **모집단.** 공식 번역 판정 360줄(1회차, 조건 셋)에 붙은 주요(major)와 치명(critical) 오류 270개입니다.
- **표본.** 270개 가운데 30개를 씨앗값 20261204로 무작위로 뽑았습니다(`false_alarms.py sample`). 같은 페이지의 같은 오류가 다른 조건에서 다시 뽑힌 경우가 있어, 서로 다른 오류는 30개보다 적습니다.
- **갈래.** 오류마다 아래 넷 가운데 하나를 붙였습니다. 두 갈래가 함께 맞으면 원인이 분명한 쪽을 C, B, D 차례로 고릅니다.
  - A 진짜 오류: 한국어가 대응하는 영어의 뜻을 바꾸거나 철자를 틀렸습니다.
  - B 현지화와 의역: 이름, 화폐, 의성어, 문장 구조를 한국 독자에 맞게 바꿨고 장면의 뜻은 그대로입니다(Pepper를 “후추”로, Ko를 “콤”으로).
  - C 항목 대응 차이: 번역자가 항목을 나누거나 합치거나 차례를 바꿔, 판정이 다른 영어 항목과 견줬습니다. 실제로 대응하는 영어와 견주면 맞는 번역입니다.
  - D 심각도 과대: 뜻은 같고 작은 뉘앙스만 빠져, 오류라 해도 사소(minor)한 정도입니다.
- **두 판정자.** 첫 판정자는 연구를 진행한 Claude Code 세션(서브에이전트)입니다. 갈래 정의는 30개 표본을 읽으며 정했습니다. 그래서 정의를 다 쓴 뒤 같은 정의와 같은 30개를 claude-sonnet-5-5(격리한 `claude -p`)에 맡겨, 첫 판정자의 갈래를 보이지 않고 따로 판정하게 했습니다(`false_alarms.py second`).
- **우연 기준선.** 실험 A의 “열화를 찾았다”는 열화한 항목 번호에 오류가 붙었는지로 셉니다. 그런데 공식 번역의 판정에서도 같은 항목에 이미 오류가 붙어 있었다면, 열화와 상관없이 찾은 것으로 셉니다. 그래서 공식 번역에서 같은 항목이 걸린 비율을 우연 기준선으로 두고, 걸린 페이지를 뺀 보정 탐지율을 `summarize.py`에 더했습니다.

## 2. 결과

두 판정자는 30개 가운데 28개에서 같은 갈래를 골랐습니다(평가자 간 일치도 Cohen's kappa 0.910). 갈린 두 개는 위 우선순위로 정했습니다.

- 21번: 첫 판정자 D, 두 번째 C. C와 D가 함께 맞아 C로 정했습니다.
- 25번: 첫 판정자 B, 두 번째 D. 문장 구조를 바꾼 의역이라 B로 정했습니다.

| 갈래 | 개수 | 비율(95% 구간) | 예 |
| --- | --- | --- | --- |
| A 진짜 오류 | 7 | 23.3%(11.8\~40.9%) | “2:00 AM”을 '오전 2월'로, '3 Pinkmoon'을 '오후 3월'로 옮긴 날짜와 시각, '들러주셔서'를 '들려주셔서'로 쓴 철자, “give you a good lesson”(혼내 주다)을 “좋은 내용 가르쳐 줬을 게다”로 옮긴 관용구 |
| B 현지화와 의역 | 10 | 33.3%(19.2\~51.2%) | Pepper를 '후추'로, Carrot을 '당근'으로, Shichimi를 '칠미'로, Ko를 '콤'으로, 발소리 'Tam'을 '총'으로 옮긴 번역 |
| C 항목 대응 차이 | 8 | 26.7%(14.2\~44.4%) | 영어 1번 “HEY!”와 2번이 한국어에서 차례가 바뀐 E32P06, 의성어 차례가 다른 E01P01 |
| D 심각도 과대 | 5 | 16.7%(7.3\~33.6%) | “But why?”를 “뭐지?”로 옮긴 번역 |

진짜 오류 7개는 서로 다른 오류로 세면 5개입니다. “오전 2월”과 “오후 3월”이 두 조건에서 한 번씩 더 뽑혔습니다.

우연 기준선과 보정 탐지율은 [`summary.md`](summary.md) 실험 A 절의 보정 표에 있습니다. 1회차의 주요 이상 기준만 옮기면 아래와 같습니다.

| 조건 | 우연 기준선 | 보정 전 탐지율 | 보정 탐지율 |
| --- | --- | --- | --- |
| 텍스트만 | 10.0% | 35.8% | 29.2% |
| 이미지 | 9.2% | 66.7% | 59.2% |
| 빈 이미지 | 13.3% | 40.8% | 32.5% |

모든 심각도 기준은 우연 기준선이 45.8\~54.2%로 높습니다. 공식 번역에서도 열화할 항목에 절반쯤 이미 어떤 오류든 붙어 있었다는 뜻입니다. 그래서 모든 심각도 기준의 보정 전 탐지율(87.5\~95.0%)은 판정 모델의 구별력을 크게 부풀려 보입니다. 보정하면 36.7\~50.8%로 내려갑니다.

## 3. 왜 이렇게 나왔는가

- **현지화.** 판정 프롬프트(GEMBA-MQM, `src/translation_pipeline/grading.py`)은 정확성 갈래에 오역(mistranslation)을 두고, 현지화한 이름을 오류에서 빼라는 줄은 두지 않습니다. Pepper&Carrot 한국어판은 등장인물과 화폐 이름을 뜻으로 옮겼고, 판정 모델은 뜻으로 옮긴 이름을 오역으로 읽었습니다. 표본의 B 10개 가운데 6개가 이름입니다.
- **항목 대응.** 실험 A는 번역자가 SVG 요소를 나누고 합친 탓에 영어와 한국어를 따로 번호 매겼습니다(계획서 5.4절). 표본의 C 8개는 모두 차례가 바뀌거나 항목 수가 다른 페이지에서, 같은 번호의 영어와 견준 것으로 읽히는 오류였습니다.
- **열화 탐지에는 덜 걸립니다.** 현지화와 항목 대응은 열화 전후에 같이 있습니다. 그래서 절대 비율은 부풀지만, 같은 페이지를 짝지어 견주는 McNemar 검정의 텍스트와 이미지 차이는 보정 뒤에도 남았습니다.

## 4. 확인 결과로 바뀌는 것

- 실험 A의 주 지표는 주요 이상 기준의 보정 탐지율로 씁니다. README와 글에 쓰는 숫자는 보정 탐지율이고, 보정 전 숫자는 함께 적되 우연 기준선을 붙입니다. 보정 탐지율은 본 시험 결과를 본 뒤 정했고, 계획서 10절에 그렇게 적었습니다.
- 판정 프롬프트에 이름 대응표와 두 줄을 더한 2회차를 같은 날 실행했습니다. 결과는 7절에 있고, 1회차의 숫자는 바꾸지 않았습니다.
- 공식 번역에서 찾은 진짜 오류는 Pepper&Carrot 번역 저장소에 알릴 거리입니다. 밖으로 보내는 일이라, 2026-12-04 요청자가 고른 대로 5d 단계에서 공개 리포지토리, 글과 함께 묻습니다(텍스트 연구 계획서 8절 5d 줄).

## 5. 확인하지 못한 것

- 갈래 정의를 표본을 읽기 전에 미리 적지 않았습니다. 두 번째 판정자와의 일치도는 정의가 일관되게 적용됐다는 근거이지, 정의가 맞다는 근거는 아닙니다.
- 두 번째 판정자는 사람이 아니라 Claude 모델입니다. 같은 계열의 모델이 판정한 오류를 같은 계열이 다시 나눈 것이라, 사람 판정자와의 일치는 확인하지 못했습니다.
- 표본은 회차마다 30개라 갈래 비율의 95% 구간이 20\~30%포인트 넓습니다. 7절의 추정 개수도 같은 폭으로 흔들립니다.
- 이미지 판정과 텍스트 판정이 공식 번역에 다는 오류의 갈래가 다른지는 표본이 작아 나누어 보지 않았습니다.

## 6. 다시 실행하는 법

```
cd ~/code/translation-pipeline
uv run python studies/comic-image-translation/false_alarms.py sample
uv run python studies/comic-image-translation/false_alarms.py second
uv run python studies/comic-image-translation/name_table.py
uv run python studies/comic-image-translation/judge_pages.py --judge claude-r2 --workers 3
uv run python studies/comic-image-translation/false_alarms.py sample claude-r2
uv run python studies/comic-image-translation/false_alarms.py second claude-r2
uv run python studies/comic-image-translation/summarize.py
```

`sample`은 판정 결과 CSV와 `.work/comic/outputs/judge/`의 판정 답이 있어야 합니다. 첫 판정자의 갈래와 최종 갈래는 `false-alarms.csv`와 `false-alarms-r2.csv`에 있고, 두 번째 판정을 다시 실행하면 두 번째 판정자의 열만 견줄 수 있습니다.

## 7. 2회차 판정: 이름 대응표를 넣은 지시문

2회차 판정자(`judge_pages.py --judge claude-r2`)는 1회차와 같은 모델(claude-sonnet-5-5)과 같은 지시문에 세 가지를 더했습니다. 판정할 페이지에 나오는 이름의 대응표(`cases/names.json`, 32개 에피소드 203쌍), “현지화한 이름, 화폐, 의성어는 대응표를 따르면 오류가 아니다” 줄, “번호가 아니라 뜻으로 항목을 맞춘 뒤 판정하라” 줄입니다. 2026-12-04 03:41\~04:09에 720회를 실패 없이 판정했고, 결과는 `judge-detection-r2.csv`에 따로 있습니다.

| 지표(주요 이상 기준) | 1회차 텍스트 | 1회차 이미지 | 2회차 텍스트 | 2회차 이미지 |
| --- | --- | --- | --- | --- |
| 공식 번역 거짓양성률 | 47.5% | 44.2% | 21.7% | 20.0% |
| 우연 기준선 | 10.0% | 9.2% | 5.0% | 5.0% |
| 보정 탐지율 | 29.2% | 59.2% | 22.5% | 45.0% |

2회차의 텍스트 대 이미지 McNemar 검정은 b=3, c=30이고, 빈 이미지의 보정 탐지율은 20.0%로 텍스트와 비슷했습니다. 모든 조건의 값과 구간은 [`summary.md`](summary.md)의 `claude-r2` 줄에 있습니다.

2회차가 공식 번역에 단 주요 오류 91개에서도 같은 씨앗값으로 30개를 뽑아 같은 갈래와 우선순위로 나눴습니다. 두 판정자는 24개에서 같은 갈래를 골랐습니다(kappa 0.726). 갈린 6개는 1절의 정의와 우선순위로 정했고, 결과는 첫 판정자의 갈래와 같습니다. 추정 개수는 갈래 비율에 전체 주요 오류 수를 곱한 값이라 구간이 넓습니다.

| 갈래 | 1회차(270개 가운데) | 2회차(91개 가운데) |
| --- | --- | --- |
| A 진짜 오류 | 7/30, 추정 63개 | 10/30, 추정 30개 |
| B 현지화와 의역 | 10/30, 추정 90개 | 4/30, 추정 12개 |
| C 항목 대응 차이 | 8/30, 추정 72개 | 9/30, 추정 27개 |
| D 심각도 과대 | 5/30, 추정 45개 | 7/30, 추정 21개 |

- 현지화 거짓양성이 가장 크게 줄었습니다(추정 90개에서 12개). 남은 B는 의성어(“Tam”을 “총”으로)와 의역이라 이름 대응표가 닿지 않는 것들입니다.
- 항목 대응 차이는 줄었지만 남았습니다. 남은 9개 가운데 E01P02, E06P05, E07P05는 한국어 SVG에 같은 글이 두 번 들었거나 항목이 영어보다 많은 페이지라, 지시문 한 줄로는 풀리지 않습니다. 다음 회차 후보는 영어와 한국어 항목을 미리 맞춘 목록입니다.
- 대가도 있습니다. 진짜 오류로 판정한 주요 오류도 추정 63개에서 30개로 줄었고, 이미지 조건의 보정 탐지율도 59.2%에서 45.0%로 내려갔습니다. 2회차 판정자는 전체적으로 오류를 덜 다는 쪽으로 움직였습니다. 2026-12-04 요청자가 2회차를 주 판정자로 정했습니다. 판정을 운영 품질 검사에 쓰면 사람이 낸 번역에 오류를 다는 비율이 낮아야 검수자가 알림을 믿기 때문이고, 1회차 숫자는 비교로 함께 적습니다(계획서 10절 2회차 행).
- 실험 B에는 2회차 판정자가 맞지 않았습니다. 같은 날 엔진 번역 360개를 2회차로 다시 매기자 claude-image와 claude-text의 통과율이 둘 다 60.8%가 됐습니다(1회차 94.2%와 80.0%, 두 번역의 McNemar b=12, c=12). 2회차가 단 주요 오류는 claude-image 64개 가운데 61개, claude-text 68개 가운데 54개가 'terminology/inconsistent use'였습니다. 엔진은 이름 대응표를 받지 않고 번역했는데, 판정은 대응표와 다른 이름을 오류로 매긴 것입니다. 요청자가 엔진에도 같은 대응표를 주고 다시 번역하는 안을 골랐고, 대응표를 주고 다시 한 번역을 같은 판정자로 매기자 이미지와 함께 번역한 쪽이 99.2%, 텍스트만 넣은 쪽이 93.3%였습니다(McNemar b=0, c=7, 계획서 10절).

## 용어

| 쓴 낱말 | 원문 낱말 | 출처 |
| --- | --- | --- |
| 거짓양성 | false positive(FP) | [Google 머신러닝 단기집중과정 한국어판 「거짓양성」](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall?hl=ko)(2026-12-06 확인). 2026-12-04에는 보안 분야 원문(Check Point 한국어판)의 '오탐'으로 썼습니다 |
| 현지화 | localization | [Apple 개발자 한국어판](https://developer.apple.com/kr/localization/), writing-guides 용어집 |
| 평가자 간 일치도 | inter-rater agreement | [KoreaScience 논문 제목](https://www.koreascience.or.kr/article/JAKO201624238397065.page?lang=ko), writing-guides 용어집 |
| 우연 기준선 | chance baseline | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)(“기준선”, “우연” 0건). 공식 번역에서 같은 항목이 걸린 비율이라는 뜻을 1절에 풀어 썼습니다 |
| 보정 탐지율 | corrected detection rate | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko). 보고서 용어 표(`docs/public-release/sources.md`)와 같은 낱말입니다. 우연 기준선에 든 페이지를 뺀 탐지율이라는 뜻을 1절에 풀어 썼습니다 |
| 보정 전 탐지율 | uncorrected detection rate | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko). 우연 기준선을 빼지 않은 실험 A의 탐지율입니다 |
| 공식 번역 거짓양성률 | false-positive rate on the official translation | [Google 머신러닝 단기집중과정 한국어판 「거짓양성률」](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall?hl=ko)(2026-12-06 확인). 2026-12-04에는 한국어 원문을 찾지 못해 '오탐률'로 썼습니다. 본문에서는 공식 번역에 주요 오류가 하나라도 붙은 페이지 비율입니다 |
| 진짜 오류 | true error | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)(“실제 오류” 0건, 가까운 “참양성”은 예측 하나를 세는 낱말이라 쓰지 않음). 1절 A 갈래의 정의를 따릅니다 |
| 항목 대응 차이 | item misalignment | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko). 1절 C 갈래의 정의를 따릅니다 |
| 심각도 과대 | severity overestimation | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)(“심각도” 0건). 1절 D 갈래의 정의를 따릅니다 |
| 빈 이미지 | blank image | Kimura and Suzuki(WMT 2026)의 IAJ-blank 조건. 출처 없음. 한국어 원문을 찾지 못했습니다(찾아본 곳: writing-guides 용어집, 2026-12-04). 같은 크기의 흰 이미지입니다 |
| 판정 프롬프트 | judge prompt | [Claude 문서 한국어판 「시스템 프롬프트」](https://platform.claude.com/docs/ko/build-with-claude/prompt-engineering/system-prompts)(2026-12-09 확인, 보고서 용어 표와 같은 출처). GEMBA-MQM 지시문(`grading.py`)을 가리킵니다 |
| 판정 답 | judge reply | 출처 없음. 찾지 못함: 2026-12-04 writing-guides 용어집, 2026-12-10 [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko). 판정 모델이 돌려준 JSON 답입니다 |
| 갈래 비율 구간 | proportion confidence interval | [KoreaScience 논문](https://koreascience.kr/article/JAKO200508824116002.page)의 한국어 키워드 “Wilson 신뢰구간”(2026-12-09 확인). 갈래마다 비율의 95% Wilson 신뢰구간입니다 |

## 근거

근거: 아래 자료로 작성했습니다.

- 판정 답과 결과: `results/judge-detection.csv`, `results/judge-detection-r2.csv`, `.work/comic/outputs/judge/`(git 밖), `false-alarms.csv`, `false-alarms-r2.csv`
- 갈래 비율 구간: Wilson 점수 구간(`summarize.py`의 `wilson`)
- 일치도: Cohen's kappa, [Cohen 1960](https://doi.org/10.1177/001316446002000104)
- 판정 프롬프트: GEMBA-MQM(`src/translation_pipeline/grading.py`)
