# 결과 보기 페이지(D5)

웹코믹 페이지마다 영어판 그림, 오류를 넣은 번역을 판정한 결과, 대사와 엔진 번역, 자동 평가 점수를 한 화면에 보이는 정적 페이지입니다. 화면 꼴은 2026-12-10 시안 A 5차 수정안이고, 디자인 시스템은 kyle-design-systems의 Cobalt Trace 오렌지 테마입니다(결정 0019, 0020).

## 만들기

```sh
uv run python studies/comic-image-translation/viewer/build_viewer.py --kr-img <한국어판 페이지 그림 폴더>
```

- 결과는 `.work/d5-site/`에 쓰입니다(git 밖). `index.html`을 브라우저로 엽니다.
- 페이지 글자(SVG)와 영어판 그림은 `fetch_pages.py`가 받은 `.work/comic/`에서 읽습니다. 다른 폴더면 `--comic`으로 줍니다.
- 그림 위 번호와 마우스를 올렸을 때의 상자는 Inkscape가 글 요소마다 그린 상자(`inkscape --query-all`)로 정합니다. 이 SVG는 Inkscape로 만든 파일이고, 글이 SVG 1.2의 `flowRoot`라 브라우저는 그리지 못합니다.
  - Ubuntu에서는 `sudo apt-get install --no-install-recommends inkscape`로 설치합니다(2026-12-10 Ubuntu 26.04 저장소 1.4.3, 내려받기 46MB).
  - Inkscape가 없으면 영어판과 한국어판 그림을 견줘 글자가 칠해진 자리를 쓰고(`--kr-img`), 그것도 없으면 SVG 글 영역을 씁니다. 이 두 값은 글이 빽빽한 페이지에서 글자 옆으로 비켜 납니다.
- `--pages E01P01,E02P03`으로 몇 페이지만 만들 수 있습니다.

## 들어가는 페이지

오류를 넣은 120페이지를 모두 만듭니다. 오류를 넣은 대사 번호와 판정의 '오류로 표시한 대사'는 한국어판 대사를 한국어판의 읽는 차례로 센 번호입니다.

- 영어판과 한국어판의 글 요소 id가 같은 차례로 같은 44페이지는 영어 대사 한 줄과 공식 번역 한 줄을 짝지어 보입니다.
- 나머지 76페이지는 한국어판이 말풍선을 나누거나 합치거나 차례를 바꿔 이 짝을 정할 수 없습니다. 이 페이지는 두 목록으로 보이고, 목록 위 첫 문장에 영어판과 한국어판의 대사 수와 짝을 정하지 못한 이유를 적습니다.
  - 영어판 대사와 엔진 번역(영어판 차례, 엔진은 영어 대사를 하나씩 옮겼습니다)
  - 공식 번역(한국어판 차례, 번호는 테두리만 있는 원)
- 2026-12-10에 센 76페이지의 갈래: 대사 수가 같은 48페이지(위치로 짝지으면 15페이지만 모든 줄이 맞음), 한국어판이 말풍선을 나누거나 합쳐 대사 수가 다른 28페이지.

## 화면 차례

1. 사이트 머리: 제목과 리드 두 문장. 리드는 120페이지 전체 결론(엄격한 기준으로 오류를 표시한 페이지 22.5%에서 45.0%)을 먼저 쓰고, 시험 방법을 그 뒤에 씁니다.
2. 페이지 목록과 페이지 제목
3. 왼쪽에 영어판 그림, 오른쪽에 「원문과 번역」. 영어 원문, 공식 번역, 엔진 번역만 둡니다.
4. 그 아래 「오류를 넣은 번역을 판정한 결과」. 공식 번역과 오류를 넣은 번역을 두 줄로 붙이고, 바꾼 낱말에 표시한 뒤 판정 결과를 둡니다. 판단할 대사를 먼저 보이고 판정을 뒤에 두는 차례는 writing-guides `design/general/visual-design.md` 3.1절을 따릅니다.
5. 「자동 평가 점수」. 3\~5의 절 사이는 1px 선과 위아래 32px로 나눕니다.
6. 페이지 끝의 「120페이지 전체 결과와 시험 방법」: 표, 심각도 세 등급의 정의(GEMBA-MQM 프롬프트), 시험 방법. 그림이 따라 내려오는 두 칸 격자 밖에 두어, 그림이 이 절을 덮지 않습니다. 맨 위 막대의 「전체 결과와 시험 방법」 링크가 이 절로 갑니다.

머리의 글자 크기는 2026-12-10에 참고 페이지 다섯 곳(Distill, GOV.UK, Our World in Data, Nerfies, 토스 기술 블로그)에서 잰 가운데 값입니다. PC는 제목 44px, 리드 19px이고, 휴대폰은 제목 32px, 리드 18px입니다. 리드, 절 첫 문장, 맨 아래 표와 문단은 모두 문단 폭 40em을 씁니다. 열이 셋인 작은 표를 문단 폭에 두는 것은 같은 날 잰 GOV.UK 두 곳과 Wikipedia의 꼴입니다.

## 파일

| 파일 | 하는 일 |
| --- | --- |
| `build_viewer.py` | 결과 CSV와 JSON, 페이지 글자, 그림으로 `data.js`, 그림, 썸네일을 만들고 템플릿과 아이콘을 옮깁니다 |
| `lettering_boxes.py` | 말풍선마다 그림 위 번호 자리와 마우스를 올렸을 때 보일 상자를 측정합니다 |
| `test_lettering_boxes.py` | 번호 자리를 글자가 칠해진 자리와 SVG 글 영역 가운데 어디서 가져오는지 시험합니다 |
| `index.html` | 화면 템플릿입니다. `data.js`의 `window.D5`를 읽습니다 |
| `icons/`, `build_icons.mjs` | 파비콘과 앱 아이콘 여섯 파일입니다. 한글과 라틴 문자를 함께 그린 기호(한a)를 오렌지 원 위에 흰색으로 둡니다 |
| `third_party/material-symbols-language-korean-latin.svg`, `third_party/material-symbols-LICENSE` | 아이콘 기호의 원본과 그 라이선스(Apache-2.0) 전문입니다 |
| `feedback-ledger.md` | 시안 회차마다 받은 지적과 그 지적이 화면에 반영됐는지 적은 대조표입니다 |
| `../translate_why.py` | 오류를 넣은 이유의 영어 문장을 한국어로 옮겨 `../results/degradations-why-ko.json`에 씁니다 |

## 라이선스

- 페이지 그림, 공식 번역: Pepper&Carrot, David Revoy, CC BY 4.0. 한국어 번역 Jihoon Kim, Shikamaru "initbar" Yamamoto.
- Inkscape: GPL-2.0-or-later. 상자를 측정하는 도구로 실행만 하고, 리포지토리와 만든 페이지에는 넣지 않습니다.
- 아이콘 기호: Material Symbols `language_korean_latin`(둥근 꼴, 굵기 600), Google, Apache-2.0([google/material-design-icons](https://github.com/google/material-design-icons)).
