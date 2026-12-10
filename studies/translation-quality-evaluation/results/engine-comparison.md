# 운영 초안, 제로샷 Claude, opus-mt의 엔진 비교

> 날짜: 2026-12-04(2026-12-06 제로샷 Claude 행을 더함, 2026-12-08 같은 날 세 번 판정으로 4절 둘째 줄을 바로잡음)
> 실행한 컴퓨터: 데스크탑(WSL2, GTX 1660 SUPER 6GB), `desktop-requests/2026-12-03-desktop.md` 2절
> 결과 파일: `translation-scores.csv`(글과 시스템마다), [`translation-scores-summary.csv`](translation-scores-summary.csv)(묶음마다)

엔진 비교는 mantle-kr-herald의 평가 사례 133건에서 운영 초안과 오픈 번역 모델 opus-mt를 같은 지표로 견준 결과입니다. 2026-12-06에는 `claude -p`에 번역 지시 한 줄만 준 Claude(`claude-opus-5-5`)를 기준선으로 더했습니다. 운영 초안이 chrF와 COMET에서 앞섰습니다. MQM 통과율은 날이 다른 판정끼리 견주면 운영 초안(12-03 판정 79.7%)이 제로샷 Claude(12-06 판정 44.4%)보다 높았지만, 2026-12-08에 같은 판정으로 두 행을 같은 날 세 번 판정하자 제로샷 Claude가 72.2\~76.7%, 운영 초안이 65.4\~68.4%로 순서가 뒤집혔습니다(4절). 채널 기준 위반 글 수는 opus-mt가 적었습니다(2절). 사람이 고친 41건만 보아도 COMET이 0.9139와 0.7755, MQM 통과율이 73.2%와 4.9%였습니다. 규칙 기반 후처리는 두 엔진 모두에서 채널 기준 위반을 크게 줄였지만, opus-mt의 COMET은 후처리를 걸어도 거의 그대로였습니다.

## 1. 측정하는 법

- 견준 시스템은 여섯입니다. 2026-12-06에 제로샷 Claude와, 같은 출력에 규칙 기반 후처리를 건 버전을 더했습니다. 제로샷 Claude는 `translate_claude.py`가 운영 지시문과 용어집 없이 “Translate the following English social media post into natural Korean.”으로 시작하는 지시 한 줄과 원문만 `claude -p`에 넘긴 출력이고, 채점은 같은 `claude-sonnet-5-5`로 했습니다(`claude-opus-5-5-zeroshot-grades.claude-sonnet-5-5.csv`). 처음 넷은 운영 초안(herald DB의 `lineage` 표에 남은 초안, 새 호출 없음), [`Helsinki-NLP/opus-mt-tc-big-en-ko`](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-ko)(CC-BY-4.0), 그리고 둘에 규칙 기반 후처리(`../rules/herald-standard.toml`, [`rules-layer.md`](rules-layer.md))를 건 출력입니다.
- 참조는 사람이 낸 글에 같은 규칙 기반 후처리를 건 글입니다(`score_translations.py` 머리 주석). 사람이 낸 글에도 채널 기준 위반이 남아 있어, 손대지 않은 참조는 기준을 지킨 출력을 깎기 때문입니다.
- chrF는 sacrebleu의 기본값으로 묶음마다 말뭉치 점수를 냈습니다. COMET은 [`Unbabel/wmt22-comet-da`](https://huggingface.co/Unbabel/wmt22-comet-da)(Apache-2.0)로 글마다 점수를 내고 평균했습니다. 원문과 번역의 줄바꿈은 공백 하나로 바꿔 넣었습니다.
- 채널 기준 위반은 `src/translation_pipeline/standard.py`의 다섯 검사(본문의 `Mantle` 로마자, '맨틀' 뒤 로마자 이름, `L1`과 `L2`, 안내 문구, 한국 계정 글 링크)로 집계했습니다.
- MQM 통과율은 노트북이 2026-12-03 `claude-sonnet-5-5`로 매긴 값입니다([`production-drafts-grading.md`](production-drafts-grading.md)). 합격은 critical과 major 오류가 없는 글입니다. 데스크탑에서 다시 만든 opus-mt 출력 133건은 노트북 출력과 해시가 같았습니다(`item_id`와 `output`의 SHA-256 `e6a1cf50…203a`). 그래서 노트북의 MQM 채점이 엔진 비교의 COMET과 같은 출력을 보았습니다.
- 평가 사례 목록은 커밋된 133건(`../cases/herald-cases.csv`)입니다. 사람이 고친 글은 오류 분석(`herald-edits.md`)에서 42건이지만, X 아티클 본문을 받지 못해 링크만 번역된 입력 실패 1건(0번)을 평가 사례에서 빼 41건입니다(계획서 0절). 2026-12-04 04:01에 운영 DB를 다시 읽으니, 노트북이 읽은 뒤 사람이 고치지 않고 낸 글 2건이 더 있었습니다. 2건은 빼고 133건으로 측정했습니다.
- 데스크탑의 opus-mt 번역은 GPU에서 133건에 81초, 가장 큰 프로세스의 RSS가 약 2.0GiB였습니다. COMET 채점은 532행(133건 × 시스템 넷)에 1분 51초(모델 읽기 포함)가 걸렸고, 최고 메모리는 실행 중에 읽은 스코프의 cgroup `memory.peak` 5.61GiB(페이지 캐시 포함, 로그 파일에는 남지 않음), 가장 큰 프로세스의 RSS 5.45GiB였습니다. 같은 명령을 두 번 실행해 532행이 모두 같은 것을 확인했습니다.

## 2. 결과

시스템마다 지표 넷을 모은 표입니다. chrF와 COMET은 클수록 참조에 가깝고, 위반 글은 채널 기준 검사에 하나라도 걸린 글 수입니다.

| 시스템 | chrF | COMET | 위반 글(133건 중) | 위반 수 | MQM 통과율 | critical 오류 |
| --- | --- | --- | --- | --- | --- | --- |
| 운영 초안 | 97.50 | 0.9232 | 51 | 85 | 79.7%(106/133) | 0 |
| 운영 초안 + 규칙 기반 후처리 | 98.91 | 0.9259 | 14 | 19 | 66.2%(88/133, 12-07 판정) | 3 |
| 제로샷 Claude | 69.57 | 0.8784 | 43 | 79 | 44.4%(59/133) | 0 |
| 제로샷 Claude + 규칙 기반 후처리 | 70.58 | 0.8796 | 16 | 24 | 채점하지 않음 | 채점하지 않음 |
| opus-mt | 54.68 | 0.7644 | 31 | 41 | 2.3%(3/133) | 105 |
| opus-mt + 규칙 기반 후처리 | 55.24 | 0.7644 | 9 | 11 | 채점하지 않음 | 채점하지 않음 |

사람이 고친 41건만 나눈 표입니다. 위 표에 섞인 참조 편향(3절)이 없는 묶음이라, 엔진 사이 비교는 41건 표로 읽습니다.

| 시스템 | chrF | COMET | 위반 글(41건 중) | MQM 통과율 |
| --- | --- | --- | --- | --- |
| 운영 초안 | 95.58 | 0.9139 | 23 | 73.2%(30/41) |
| 운영 초안 + 규칙 기반 후처리 | 97.64 | 0.9176 | 6 | 53.7%(22/41, 12-07 판정) |
| 제로샷 Claude | 68.01 | 0.8817 | 21 | 43.9%(18/41) |
| 제로샷 Claude + 규칙 기반 후처리 | 69.53 | 0.8841 | 7 | 채점하지 않음 |
| opus-mt | 52.05 | 0.7755 | 15 | 4.9%(2/41) |
| opus-mt + 규칙 기반 후처리 | 53.02 | 0.7752 | 3 | 채점하지 않음 |

- 규칙 기반 후처리를 건 뒤 남은 위반은 두 엔진 모두 '맨틀' 뒤 로마자 이름 한 갈래였습니다(운영 초안 19개, opus-mt 11개). 사람이 아직 음역하지 않은 제품과 프로젝트 이름입니다([`rules-layer.md`](rules-layer.md) 5절).
- opus-mt의 위반 글 수가 운영 초안보다 적은 것은 기준을 더 잘 지켜서가 아닙니다. opus-mt는 안내 문구 검사(운영 초안 23개)에 걸리는 문장을 만들지 않았고, COMET이 가장 낮은 글은 0.4647이었습니다(운영 초안은 0.8478).
- 운영 초안의 COMET 중앙값은 0.9226, opus-mt는 0.7593이었습니다.

제로샷 Claude는 같은 133건을 `claude -p`로 세 번 번역해 흩어짐을 측정했습니다(계획서 5절, `repeat-spread.csv`). 1회차가 위 표의 값입니다.

| 회차 | chrF | 위반 글 | chrF(+ 규칙 기반 후처리) | 위반 글(+ 규칙 기반 후처리) |
| --- | --- | --- | --- | --- |
| 1 | 69.57 | 43 | 70.58 | 16 |
| 2 | 69.61 | 43 | 70.59 | 16 |
| 3 | 69.31 | 42 | 70.30 | 15 |

- 세 회차의 chrF 표준편차는 0.16이고, 위반 글은 한 건 안에서 움직였습니다. 표의 엔진 사이 차이(chrF 15점 이상)는 세 회차의 흩어짐보다 훨씬 큽니다.
- 세 회차가 글자까지 같은 글은 133건 가운데 3건이었고, 두 회차끼리 견준 chrF는 88.45\~88.72였습니다. 같은 지시로도 문장은 매번 다르게 나오지만 지표는 거의 움직이지 않았습니다.
- COMET과 MQM 통과율은 1회차만 측정했습니다(5절).

- MQM 통과율은 판정한 날이 행마다 다릅니다(운영 초안과 opus-mt 2026-12-03, 제로샷 Claude 12-06, 규칙 기반 후처리 12-07). 같은 운영 초안을 12-07에 다시 판정하자 79.7%가 66.9%(89/133)로 내려갔으므로([`production-drafts-grading.md`](production-drafts-grading.md) 2.3절), 날이 다른 행끼리는 날 사이 변동만큼의 차이를 넓혀 읽지 않습니다. 같은 날 매긴 운영 초안과 규칙 기반 후처리는 66.9%와 66.2%였습니다.

## 3. 왜 이렇게 나왔는가

- 사람이 그대로 낸 92건은 참조(낸 글)가 곧 운영 초안입니다. 그래서 92건에서 운영 초안은 규칙 기반 후처리를 걸면 chrF 100.00이 되고, 전체 133건의 chrF와 COMET은 운영 초안에 유리합니다. 사람이 고친 41건만 나눈 표를 같이 둔 이유입니다. 사람이 고친 41건에서도 운영 초안의 chrF는 95.58(규칙 기반 후처리를 걸면 97.64)로, 사람이 고친 양이 글 전체에서 작았습니다.
- 제로샷 Claude는 critical 오류가 0개였지만 major 오류가 99개였습니다. 위반 79개 가운데 61개가 본문의 `Mantle` 로마자, 10개가 한국 계정 글 링크, 8개가 `L1`과 `L2`로, 운영 지시문과 용어집이 정한 표기를 모르는 데서 온 위반입니다. 규칙 기반 후처리를 건 뒤에는 '맨틀' 뒤 로마자 이름 24개만 남았습니다. 사람이 고친 41건에서도 제로샷 Claude의 COMET은 0.8817로 운영 초안 0.9139보다 낮았습니다.
- MQM 채점은 opus-mt 출력 133건 가운데 67건에 critical 오류를 하나 이상 매겼고, critical 오류는 모두 105개였습니다. 왜 뜻을 놓쳤는지는 이번에 가르지 않았습니다(5절). 규칙 기반 후처리는 용어 표기와 링크만 바꾸고, opus-mt의 COMET은 후처리를 건 뒤에도 0.7644로 같았습니다.

## 4. 비교 결과로 바뀌는 것

- 오픈 번역 모델 갈래에서 opus-mt는 운영 초안을 대신할 후보가 아닙니다. 계획서 4절의 다음 오픈 모델 후보(MADLAD-400-3B)는 같은 평가 데이터와 6절의 명령으로 측정합니다.
- 바로잡음(2026-12-08): 2026-12-06에는 4절의 같은 줄에 “운영 지시문과 용어집을 뺀 지시 한 번 번역은 MQM 통과율이 79.7%에서 44.4%로 떨어졌으니, 운영 엔진을 바꿀 때도 지시문과 용어집을 같이 옮긴다”고 적었습니다. 두 값은 판정한 날이 달랐습니다. 같은 번역 파일을 같은 판정 지시문으로 2026-12-08에 세 번 다시 매기자 제로샷 Claude는 72.2\~76.7%로, 같은 날의 운영 초안(65.4\~68.4%)보다 높았습니다([`same-day-spread.md`](same-day-spread.md)). 그래서 MQM 통과율로는 지시문과 용어집을 같이 옮긴다는 판단이 서지 않습니다. 운영 초안이 앞선 지표는 chrF와 COMET이고(사람이 고친 41건의 COMET 0.9139와 0.8817), 채널 기준 위반 글은 두 행이 비슷했습니다(51건과 43건, 2절).
- 채널 기준은 엔진과 상관없이 규칙 기반 후처리가 위반 글을 줄였습니다(운영 초안 51건에서 14건, 제로샷 Claude 43건에서 16건, opus-mt 31건에서 9건). 엔진을 바꾸어도 규칙 기반 후처리는 그대로 둡니다.

## 5. 확인하지 못한 것

이번 측정으로 가르지 못한 것과, 확인하면 어느 결론이 바뀌는지를 모은 표입니다.

| 무엇 | 왜 | 확인하면 바뀌는 것 |
| --- | --- | --- |
| 제로샷 Claude와 opus-mt에 규칙 기반 후처리를 건 출력의 MQM 통과율 | 2026-12-07에는 운영 초안에 후처리를 건 출력만 판정했습니다. 같은 날 다시 판정한 운영 초안과 견줘 후처리가 통과율을 바꾸지 않았습니다(66.9%와 66.2%, [`production-drafts-grading.md`](production-drafts-grading.md) 2.3절) | 2절 표의 '채점하지 않음' 칸 |
| COMET과 MQM 통과율이 요청자 채점과 맞는지 | 요청자 채점 60건(계획서 5.4절)이 아직 없습니다 | 엔진 비교의 지표로 엔진을 고르는 판단이 맞는지 |
| opus-mt가 뜻을 놓친 이유 | 채점이 표시한 오류를 입력 꼴(계정 이름, 링크, 줄바꿈, 이모지)마다 나눠 세지 않았습니다 | 다음 오픈 모델 후보에 입력을 문장으로 나눠 넣을지. critical 오류 구간을 입력 꼴마다 셉니다 |
| 반복 회차의 COMET과 MQM 통과율 | 반복 2회는 GPU와 채점 호출을 아끼려고 chrF와 위반 글만 측정했습니다 | 번역을 다시 할 때 지표가 얼마나 움직이는지. 같은 번역을 다시 판정할 때의 변동은 2026-12-08에 측정했습니다(제로샷 Claude 12-06 판정 44.4%, 12-08 판정 세 번 72.2\~76.7%, [`same-day-spread.md`](same-day-spread.md) 「앞선 판정과 견줌」) |
| 두 엔진 차이의 검정값 | 차이가 커서 이번에는 구하지 않았습니다 | 다음 후보가 운영 초안과 가까우면 McNemar 검정(계획서 9절)으로 구합니다 |

## 6. 다시 실행하는 법

```bash
bash studies/translation-quality-evaluation/fetch_models.sh   # .venv와 모델 둘, 따로 연 터미널에서
systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 uv run python studies/translation-quality-evaluation/translate_open_model.py
uv run python studies/translation-quality-evaluation/translate_claude.py --run 1   # 제로샷 Claude, claude -p 133번
uv run python studies/translation-quality-evaluation/grade_production_drafts.py --translations claude-opus-5-5-zeroshot
uv run python studies/translation-quality-evaluation/translate_claude.py --run 2   # 반복, 3도 같은 꼴
uv run python studies/translation-quality-evaluation/repeat_spread.py              # 반복 3회의 흩어짐
systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 uv run python studies/translation-quality-evaluation/score_translations.py
```

입력 `.work/herald-lineage/cases.jsonl`을 만드는 법은 `desktop-requests/2026-12-03-desktop.md` 1절 4번에 있습니다.

## 근거

아래 자료로 작성했습니다.

- 결과 문서 틀: 같은 폴더의 [`production-drafts-grading.md`](production-drafts-grading.md)(측정하는 법, 결과, 왜 이렇게 나왔는가, 바뀌는 것, 확인하지 못한 것, 다시 실행하는 법)
- 숫자의 원본: `translation-scores.csv`, [`translation-scores-summary.csv`](translation-scores-summary.csv), `production-drafts-grades.claude-sonnet-5-5.csv`, `opus-mt-tc-big-en-ko-grades.claude-sonnet-5-5.csv`
- 실행 기록: 데스크탑 `.work/translations/run-translate.log`, `run-score.log`, `.work/score-rerun/time.log`(git 밖)
