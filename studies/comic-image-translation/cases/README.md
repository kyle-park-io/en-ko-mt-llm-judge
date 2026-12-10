# 만화 이미지 연구의 사례

`cases/` 폴더는 실험에 넣는 사례를 담습니다. 데스크탑이 오픈 모델 단계를 실행할 때 `git pull`로 받을 수 있게 리포지토리에 커밋합니다(계획서 8절).

- `comic-pages.csv`: Pepper&Carrot 254페이지의 목록과 고른 120페이지입니다. 글은 들어 있지 않고, 말풍선 수와 고른 여부만 들어 있습니다.
- `degradations/<페이지>.json`: 실험 A의 열화 사례입니다. 공식 한국어 번역에서 한 항목만 이미지와 어긋나게 고친 한국어 목록(`korean`), 고친 항목 번호(`item`), 열화 종류(`kind`), 어긋나는 까닭(`why`)이 들어 있습니다. `make_degradations.py`가 claude-opus-5-5로 만들었습니다.
- `names.json`: 에피소드마다 영어 이름과 공식 한국어판 이름의 대응표입니다(Pepper → 후추). 2회차 판정(`judge_pages.py --judge claude-r2`)의 지시문에 넣습니다. `name_table.py`가 claude-sonnet-5-5로 공식 번역에서 뽑았습니다.

번역 엔진의 출력은 `../results/translations/<엔진>/<페이지>.json`에 있습니다. 같은 저작자표시를 따릅니다.

실험 C2(한국어에서 영어 방향)의 번역, 열화, 판정은 `../results/ko-en/` 아래에 따로 씁니다. C2의 영어 글은 공식 영어판(원저작물)과 공식 한국어 번역을 바탕으로 만들어, 같은 CC BY 4.0과 아래 저작자표시를 따릅니다. `run_c2.sh`가 실행 순서를 담고 있습니다.

- `wipo/<en|ko>/<페이지>.json`: 두 번째 작품인 WIPO 『Let's Draw a Dream』 페이지로 나뉜 영어판과 한국어판 20페이지의 말풍선 글입니다(트랙 C, `docs/program/c1-sources.md`). PDF에 글자 층이 없어 `wipo_pages.py read`가 claude-sonnet-5-5로 페이지 그림에서 읽었습니다. 엔진 번역은 `../results/translations-wipo/<엔진>/<페이지>.json`에 있습니다.

## 저작자표시

`degradations/`, `names.json`과 아래 번역 폴더의 한국어 글은 Pepper&Carrot의 공식 한국어 번역을 바탕으로 만들었고, 원저작물과 같은 CC BY 4.0을 따릅니다.

- 원저작물: Pepper&Carrot, David Revoy, https://www.peppercarrot.com
- 한국어 번역: Jihoon Kim, Shikamaru "initbar" Yamamoto(Pepper&Carrot `langs.json`의 kr 항목)
- 라이선스: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 변경한 것:
  - `degradations/`는 공식 번역에서 페이지마다 한 항목을 일부러 틀리게 고쳤습니다. 시험용으로 만든 글이라 원저작자의 번역이 아닙니다.
  - `results/translations/`는 영어 원문을 기계 번역(opus-mt, Claude, Qwen3-VL)한 글입니다.

위 목록은 CC BY 4.0 [법률 원문](https://creativecommons.org/licenses/by/4.0/legalcode.en) 3(a)(1)절이 요구하는 저작자, 원저작물 링크, 변경했다는 표시, 라이선스와 라이선스 링크를 적은 것입니다. 같은 절의 저작권 표시와 보증 부인 표시는 원저작자가 붙여 준 경우에 그대로 유지하는 항목입니다. `cases/`의 JSON은 말풍선 글만 옮기고 원저작자의 표시 문구를 고치지 않습니다.

## 저작자표시 (WIPO 웹툰)

`wipo/`와 `../results/translations-wipo/`의 글은 아래 저작물에서 옮기거나 번역한 것이고, 원저작물과 같은 CC BY 3.0 IGO를 따릅니다.

- 원저작물: 『Let's Draw a Dream』, 글과 그림 이영욱, 세계지식재산기구(WIPO)와 문화체육관광부, https://www.wipo.int/en/web/respect-for-ip/w/news/2021/news_0001
- 저작권 표시: © WIPO 2020(두 PDF 마지막 페이지 아래의 표시)
- 라이선스: [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/)
- 변경한 것: 페이지 그림의 말풍선 글을 모델로 읽어 옮겼고(읽기 오류가 있을 수 있습니다), `translations-wipo/`는 영어 글을 Claude로 기계 번역한 글입니다. WIPO가 읽어 옮긴 글과 번역한 글을 검토하거나 보증하지 않았습니다.

