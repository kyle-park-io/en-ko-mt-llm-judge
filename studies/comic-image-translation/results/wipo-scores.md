# WIPO 『Let's Draw a Dream』 20페이지 번역의 chrF (트랙 C)

> 상태: 결과
> 만든 스크립트: `wipo_pages.py score`

정답은 한국어판을 claude-sonnet-5-5로 읽은 글을 지은이가 페이지 그림과 견줘 세 곳 고친 글이고([`wipo-eye-check.md`](wipo-eye-check.md)), 한국어판이 원문일 수 있습니다(`c1-sources.md`). 페이지 하나를 한 문장 단위로 측정합니다.

| 엔진 | 페이지 | 말뭉치 chrF |
| --- | --- | --- |
| claude-text | 20 | 27.81 |
| claude-image | 20 | 28.27 |

- 같은 방식으로 측정한 Pepper&Carrot 120페이지는 텍스트 29.25, 이미지 27.81이었다([`summary.md`](summary.md)). 두 작품 모두 이미지를 넣어도 chrF가 뚜렷하게 오르지 않았다. 20페이지라 차이를 가를 수 없고, 판정은 걸지 않았다.
- 번역 40회의 `claude -p` 비용 합은 텍스트 $0.23, 이미지 $0.91이었다(구독으로 실행해 실제로 나간 돈은 0).
