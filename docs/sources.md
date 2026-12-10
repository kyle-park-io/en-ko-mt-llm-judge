# 번역 평가 보고서의 근거 기록

`sources.md`는 `report.ko.md`(PDF는 `report.ko.pdf`)를 쓸 때 기댄 근거를 모은 기록입니다. 보고서 본문은 읽는 사람이 결론을 따라가도록 출처를 줄였고, 줄인 근거는 여기에 그대로 둡니다.

## 용어

보고서 용어 절과 본문의 표 열 이름에 쓴 낱말마다, 한국어 표기를 찾은 곳을 적은 표입니다. 쓴 낱말은 보고서의 낱말이고, 원문 낱말은 영어 원문의 낱말, 출처는 한국어 표기를 찾은 곳입니다. 한국어 표기를 쓴 한국어 문헌을 찾지 못한 낱말은 찾아본 곳과 날짜를 적었습니다.

| 쓴 낱말 | 원문 낱말 | 출처 |
| --- | --- | --- |
| LLM 판정 | LLM-as-a-judge | [AIFreeAPI 「LLM 평가 점수가 흔들릴 때: 판정기 드리프트를 보정하는 실전 방법」](https://www.aifreeapi.com/ko/posts/llm-judge-drift-calibration)의 “LLM 판정기는 요약의 충실성 … 의미 판단이 필요한 기준에만 씁니다”(2026-12-10 열람, 2026-12-10 writing-guides 용어집에서는 찾지 못함). 같은 개념의 한국어판 표기로 [Google Cloud 블로그 한국어판](https://cloud.google.com/blog/ko/topics/consulting/three-ways-to-audit-your-llm-evaluators)의 “LLM 평가자”가 있습니다(2026-12-09 열람) |
| 제로샷 | zero-shot prompting | [Google Cloud 「퓨샷 예시」 한국어판](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/prompts/few-shot-examples?hl=ko)이 “제로샷”을 퓨샷과 짝으로 씁니다. 용어 표의 ‘퓨샷’과 짝입니다(2026-12-09 확인) |
| 프롬프트, 판정 프롬프트 | prompt | [Claude 문서 한국어판 「시스템 프롬프트」](https://platform.claude.com/docs/ko/build-with-claude/prompt-engineering/system-prompts) “시스템 프롬프트에서 역할을 설정하면 …”(2026-12-09 확인) |
| 컨텍스트 윈도우 | context window | [Claude 용어집 한국어판](https://platform.claude.com/docs/ko/about-claude/glossary) “‘Context window’(컨텍스트 윈도우)는 …”(2026-12-09 확인) |
| 오류 유형, 누락, 추가 | error category, omission, addition | [「한-영 기계번역 결과물의 오류 유형 및 원인 분석」](https://koreascience.kr/article/JAKO202221737394248.page) 제목의 “오류 유형”. 누락과 추가는 홍서연(2024) 「경찰통역 오류 양상 연구」(人文科學 131집)의 표기(2026-12-09 확인) |
| 양성 일치율, 음성 일치율 | positive and negative agreement | [KoreaScience 논문 초록](https://koreascience.kr/article/JAKO201715147380378.page) “신속항원검사의 양성 일치율은 …”(2026-12-09 확인) |
| 재현율, 일반화, 과적합, 홀드아웃, 프록시, 에포크, 학습 데이터, 임곗값 | recall, generalization, overfitting, held-out data, proxy, epoch, training data, threshold | [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)의 같은 이름 항목. 예: “분류 임곗값이 0.8이라고 가정해 보겠습니다.”(2026-12-09 확인) |
| 평가자 간 일치 | inter-rater agreement | [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)의 ‘평가자 간 동의’ 항목. 본문은 일치율, kappa와 함께 쓰여 ‘일치’로 썼습니다(2026-12-09 확인) |
| 대응표본 검정 | paired test | [KoreaScience 논문 초록](https://koreascience.kr/article/JAKO201915061086307.page) “대응표본 t-검정을 실시하였다.”(2026-12-09 확인) |
| 유의수준 | significance level | [IT위키 「유의 수준」](https://itwiki.kr/w/%EC%9C%A0%EC%9D%98_%EC%88%98%EC%A4%80), [위키독스 가설 검정](https://wikidocs.net/230832)(2026-12-09 확인) |
| 눈가림 | blinding | [KoreaScience 학술대회 논문](https://koreascience.kr/article/CFKO201836263120557.page) 제목의 “이중눈가림”(2026-12-09 확인) |
| Wilson 신뢰구간 | Wilson score interval | [KoreaScience 논문](https://koreascience.kr/article/JAKO200508824116002.page)의 한국어 키워드 “Wilson 신뢰구간”(2026-12-09 확인) |
| 사후 분석 | post hoc analysis | [메디게이트뉴스 「연구자료의 통계분석」](https://medigatenews.com/news/2443279561)의 “사후분석”. 학술지 원문이 아니라 의료 전문 매체 칼럼입니다. 띄어 쓰는 꼴은 표준국어대사전 띄어쓰기 원칙을 따랐습니다(2026-12-09 확인) |
| 읽기 순서 | reading order | [Microsoft Learn 한국어판 Document Intelligence 레이아웃 모델](https://learn.microsoft.com/ko-kr/azure/ai-services/document-intelligence/prebuilt/layout)(2026-12-09 확인) |
| 재시도 | retry | [Google Cloud Storage 「재시도 전략」 한국어판](https://cloud.google.com/storage/docs/retry-strategy?hl=ko) “실패한 요청을 재시도하는 방법”(2026-12-09 확인) |
| 언어 감지 | language detection | [Cloud Translation 「언어 감지」 한국어판](https://cloud.google.com/translate/docs/advanced/detecting-language-v3?hl=ko)(2026-12-09 확인) |
| 자기 과대평가 편향 | self-preference bias | [Google Cloud 블로그 한국어판](https://cloud.google.com/blog/ko/topics/consulting/three-ways-to-audit-your-llm-evaluators) “자기 과대평가 편향: (자기중심적 …”(2026-12-09 확인) |
| 금칙어 목록 | banned phrase list | [KoreaScience 학술대회 논문 초록](https://koreascience.kr/article/CFKO201920461757885.page) “게임 내 금칙어 리스트”(2026-12-09 확인) |
| 번역 워크플로 | translation workflow | [DeepL 한국어 페이지](https://www.deepl.com/ko/translation-flow) “번역 워크플로를 처음부터 끝까지 관리하여 …”(2026-12-09 확인) |
| 클릭 유도 문구 | call to action | [Google Ads 고객센터 한국어판](https://support.google.com/google-ads/answer/6167122?hl=ko) “구체적인 클릭 유도 문구를 사용하세요.”(2026-12-09 확인) |
| 취향 수정, 글 층 | 원문 낱말 없음 | 출처 없음. 찾지 못함. 찾아본 곳: Google 머신러닝 용어집 한국어판, Google Cloud Translation Hub 「후편집」 한국어판, Claude 용어집 한국어판, Microsoft Learn 한국어 검색 ‘텍스트 레이어’, 웹 검색 ‘후편집 선호 수정’과 ‘웹툰 번역 텍스트 레이어’(2026-12-09). 뜻은 쓰인 문장 안에 풀었습니다 |
| 요약 메모리 | summary memory(앞 부분의 요약을 메모리로 다음 번역에 넘기는 방법) | [DelTA(Wang 외, ICLR 2025)](https://arxiv.org/abs/2410.08143)의 “Multi-Level Memory” 가운데 “Bilingual Summary”, [Doc-Guided Sent2Sent++](https://arxiv.org/abs/2501.08523)의 “Doc-Guided memory”. “메모리”는 writing-guides 용어집(GitLab 한국어판). 2026-12-10에 찾았고, 옛 표기 '요약 기억'을 바꿨습니다 |
| 잠정 거짓양성 | provisional false positive | [Kimura와 Suzuki(WMT 2026)](https://aclanthology.org/2026.wmt-main.20/)[25] 본문 “errors reported by judges can be interpreted as provisional false positives relative to the official translation”(2026-12-10 PDF에서 확인). “거짓양성”은 writing-guides 용어집(Google 머신러닝 단기집중과정 한국어판) |
| MQM | Multidimensional Quality Metrics | [1번 참고 문헌 원문](https://arxiv.org/abs/2310.13988) |
| GEMBA-MQM | GEMBA-MQM | [1번 참고 문헌 원문](https://arxiv.org/abs/2310.13988) |
| 통과율 | pass rate | [Google Cloud 「Gen AI Evaluation Service 개요」 한국어판](https://cloud.google.com/vertex-ai/generative-ai/docs/models/evaluation-overview?hl=ko)의 “명확한 Pass 또는 Fail 판정과 그 이유를 제공합니다. 최종 결과는 모델이 통과한 기준표와 전체 통과율을 집계한 것이며”, [표준국어대사전](https://stdict.korean.go.kr/search/searchResult.do?searchKeyword=통과율) 통과율 “검사, 시험, 심의 따위에서 정해진 기준이나 조건에 맞아 인정되거나 합격하는 비율”(2026-12-09 열람) |
| 참조 기반 지표 | reference-based metric | [Google Cloud 「번역 모델 평가」 한국어판](https://docs.cloud.google.com/translate/docs/advanced/translation-model-evaluation?hl=ko)의 “COMET은 0~1 사이의 점수를 제공하는 참조 기반 회귀 접근 방식을 사용합니다”(2026-12-09 열람) |
| 텍스트만 보는 판정 | text-only judge | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, Google 머신러닝 용어집 한국어판('텍스트 전용' 0건), [Google Cloud 「이미지 이해」 한국어판](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/image-understanding?hl=ko), 웹 검색. 원문 낱말은 [25] |
| 참조 없는 LLM 판정 | reference-free LLM judge | 출처 없음. 찾지 못함('참조 없는' 꼴): 2026-12-09 writing-guides 용어집, Google Cloud 「번역 모델 평가」 한국어판(“참조 무료(QE)”로 씀), KoreaScience 「최신 기계번역 품질 예측 연구」 초록(“정답 문장 없이”로 씀), 웹 검색 |
| 판정 변동, 판정의 일관성 | run-to-run variance, consistency of LLM-as-a-judge | [Google Cloud 블로그 한국어판](https://cloud.google.com/blog/ko/topics/consulting/three-ways-to-audit-your-llm-evaluators)의 “LLM은 확률적 특성을 지니기 때문에 일관성이 없을 수 있으며, 동일한 텍스트에 서로 다른 점수를 부여할 수 있습니다”(2026-12-09 열람). '변동'을 쓴 한국어 원문은 찾지 못했습니다(writing-guides 용어집, Google 머신러닝 용어집 한국어판, 웹 검색) |
| 참조 번역 | reference translation | [Microsoft Learn 「BLEU 점수란?」 한국어판](https://learn.microsoft.com/ko-kr/azure/ai-services/translator/custom-translator/concepts/bleu-score) |
| 번역 메모리 | translation memory | [DeepL 번역 메모리 한국어판](https://www.deepl.com/ko/customization-hub/translation-memory) |
| 한국어 존댓말 | Korean honorifics | [Cihlar 외 2026](https://aclanthology.org/2026.iaai-1.3/)의 제목 “Investigating the Automatic Translation of Korean Honorifics” |
| 번역 예시, 퓨샷 | translation examples, few-shot context | [Google Vertex AI 텍스트 번역 한국어판](https://cloud.google.com/vertex-ai/generative-ai/docs/translate/translate-text?hl=ko)의 “번역 예시를 제공하여”, “예시를 퓨샷 컨텍스트로 사용합니다” |
| 거짓양성률 | false positive rate | [Google 머신러닝 단기집중과정 한국어판](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall?hl=ko) |
| 보정 탐지율 | adjusted detection rate | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko). 4.3절 첫 문단에 정의를 적었습니다 |
| 열화 | degradation | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, 표준국어대사전(열화는 전기·전자 분야 뜻), Google 머신러닝 용어집 한국어판, 웹 검색(번역 평가 '오류 주입'). 공식 번역의 항목 하나를 그림과 어긋나게 고친 번역이고, 원문 낱말은 [25]의 degraded translations입니다 |
| 공식 번역 | official translation | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, 웹 검색(“공식 번역본” 만화, 웹툰), 네이버 보도자료, 비즈한국[17]. 보고서에서는 Pepper&Carrot과 WIPO 웹툰의 공식 한국어판입니다 |
| 이름 용어집 | character name glossary | [Google Cloud Translation 「용어집」 한국어판](https://cloud.google.com/translate/docs/advanced/glossary?hl=ko)의 “기본적으로 용어집은 각 줄에 특정 용어가 여러 언어로 포함된 텍스트 파일입니다”(2026-12-09 열람). 캔버스 번역 프로그램의 창작자 용어집(glossary)이 같은 일을 합니다[8] |
| 규칙 기반 후처리 | rule-based post-processing | [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko) 후처리 항목 “모델이 실행된 후 에 모델의 출력을 조정합니다”, [KoreaScience 「A Chinese-Korean E-Mail Translation System」 초록](https://koreascience.kr/article/CFKO200908355727724.page)의 “규칙 기반의 번역 방법”(2026-12-09 열람). 두 낱말을 이은 꼴을 쓴 원문은 찾지 못했습니다 |
| 하네스 | harness | [디지털타임스 2026-05-18 「AI에이전트 성능 좌우…'하네스 엔지니어링' 부상」](https://v.daum.net/v/20260518164520011). 원문 정의는 [29] |
| 품질 예측 | quality estimation(QE) | [고려대 「최신 기계번역 품질 예측 연구」](https://koreascience.or.kr/article/JAKO202123162176745.page)(2026-12-08 열람) |
| 사후교정 | automatic post-editing(APE) | [KoreaScience 「기계번역 사후교정」 논문](https://koreascience.or.kr/article/JAKO202015762900573.page?lang=ko)(2026-12-08 열람) |
| 오류 추정과 고쳐 쓰기 | Translate-Estimate-Refine(TEaR) | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집('고쳐 쓰기'는 후보 목록에 있음), 웹 검색(LLM 번역 '자기 개선', '자가 수정', '자기 교정' 한국어 논문). 원문 낱말은 [31] |
| 오류 추정, 고쳐 쓰기 | error estimation, refinement | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, 웹 검색(위 행과 같음). TEaR[31]의 estimate와 refine 단계입니다 |
| 12-08 전 판정, 전 판정, 사람 합격, 제로샷 번역만 합격, 고쳐 쓰기만 합격 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 현지화 | localization | [Apple 현지화 한국어판](https://developer.apple.com/kr/localization/) |
| 식자 | lettering | [17번 참고 문헌 원문](https://www.bizhankook.com/bk/article/27825) |
| 중역 | pivot translation | [표준국어대사전](https://stdict.korean.go.kr/search/searchResult.do?searchKeyword=중역) 중역(重譯) “한 번 번역된 말이나 글을 다시 다른 말이나 글로 번역함”, [정호정, 임현경 2024, InContext 4(2)](https://www.benjamins.com/catalog/ic.4.2.115che) 한국어 초록의 “‘간접번역’/’중역’”(2026-12-09 열람). 중간 언어는 [KoreaScience 2013 초록](https://koreascience.kr/article/CFKO201335553774813.page)의 “중간언어”(pivot language)입니다 |
| 기존 머신러닝 | traditional machine learning | [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko) 추론 항목 “기존 머신러닝에서 학습된 모델을 라벨이 없는 예 에 적용하여 예측을 수행하는 과정입니다”, 영어판 “In traditional machine learning”(2026-12-09 열람) |
| 오픈 모델 | open model, open-weight model | [Google 코리아 블로그의 Gemma 공개 글 “구글의 최첨단 오픈 모델 ‘젬마(Gemma)’를 공개합니다”](https://blog.google/intl/ko-kr/products/explore-get-answers/-gemma-open-models-kr/)(2024-02-21, 2026-12-09에 읽음). Vertex AI 한국어 문서는 같은 모델을 “개방형 모델”로 씁니다. writing-guides 용어집에 더했습니다 |
| 미세 조정 | fine-tuning | [Claude 용어집 한국어판](https://platform.claude.com/docs/ko/about-claude/glossary)의 ““Fine-tuning”(미세 조정)은 추가 데이터를 사용하여 사전 학습된 언어 모델을 추가로 학습하는 과정입니다”(2026-12-09 열람) |
| 비전 언어 모델 | vision language model(VLM) | [Ultralytics 용어집 「비전 언어 모델 (VLM)」 한국어판](https://www.ultralytics.com/ko/glossary/vision-language-model-vlm) |
| 문자 오류율 | character error rate(CER) | [ElevenLabs 블로그 「단어 오류율(WER)」 한국어판](https://elevenlabs.io/ko/blog/word-error-rate-wer) |
| 광학 문자 인식 | optical character recognition(OCR) | [Google Cloud Vision 「이미지의 텍스트 인식」 한국어판](https://cloud.google.com/vision/docs/ocr?hl=ko)의 “광학 문자 인식(OCR) Vision API는 이미지에서 텍스트를 감지하고 추출할 수 있습니다”(2026-12-09 열람) |
| McNemar 정확 검정 | exact McNemar test | [KoreaScience 「주변동질성 검정법의 비교분석」 초록](https://koreascience.kr/article/JAKO200111920783530.page)의 “McNemar 검정”과 키워드 “정확검정”(2026-12-09 열람) |
| Fisher 정확 검정 | Fisher's exact test | [KoreaScience 대한영상의학회지 초록](https://koreascience.kr/article/JAKO202018043256537.page)의 “스튜던트 t 검정, Fisher 정확검정, 로짓 회귀분석을 이용해”(2026-12-09 열람) |
| UGC | user-generated content | [Lenovo 용어집 「사용자 제작 콘텐츠(UGC)란 무엇인가요?」 한국어판](https://www.lenovo.com/kr/ko/glossary/user-generated-content/) |
| 평가자 모델 | judge model | [KoreaScience FubaoLM 초록](https://koreascience.kr/article/CFKO202306643317116.page)의 “평가자 모델 'FubaoLM'을 제안한다”, [AWS Bedrock 한국어판](https://docs.aws.amazon.com/ko_kr/bedrock/latest/userguide/evaluation-judge.html)의 “생성기 모델 과 평가자 모델 이라는 두 가지 모델이 필요합니다”(2026-12-09 열람) |
| 계보 | data lineage | [Google Cloud 「데이터 계보 정보」 한국어판](https://cloud.google.com/dataplex/docs/about-data-lineage?hl=ko) “데이터 계보는 데이터 출처, 이동 경로(대상), 이동 중에 발생하는 변경사항 또는 변환을 기록하여 이러한 문제를 해결합니다.”, [Microsoft Learn 한국어판](https://learn.microsoft.com/ko-kr/purview/data-gov-classic-lineage-user-guide)도 “데이터 계보”로 씁니다. [Databricks 한국어 블로그 「데이터 리니지란?」](https://www.databricks.com/kr/blog/what-is-data-lineage)은 음차 “리니지”로 씁니다. 한국어판 공식 문서의 표기를 따라 '계보'로 썼습니다(2026-12-09 확인) |
| 자동 평가, 사람 평가, 평가 데이터 | automatic evaluation, human evaluation, evaluation data | [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)의 '자동 평가'와 '인적 평가' 항목(본문 “사람 평가는 특히 정답이 없는 모델을 판단하는 데 유용합니다”), [Google Cloud Gen AI Evaluation 한국어판](https://cloud.google.com/vertex-ai/generative-ai/docs/models/evaluation-overview?hl=ko)의 “평가 데이터 세트”(2026-12-09 열람) |
| 오차 막대, 컴퓨팅 리소스 | error bars, compute resources | [Microsoft 지원 「차트에 오차 막대 추가, 변경 또는 제거」 한국어판](https://support.microsoft.com/ko-kr/office/e6d12c87-8533-4cd6-a3f5-864049a145f0), [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko) 컴퓨팅 항목 “모델 또는 시스템에서 사용하는 컴퓨팅 리소스”(2026-12-09 열람) |
| 페이지 이미지, 번역 방향 | page image, translation direction | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, Google Cloud Vision OCR 한국어판, Google Cloud 「용어집」 한국어판(“출발어 및 도착어”로만 나옴), 웹 검색. 원문 낱말은 [10], [11] |
| 만화 번역, 품질 검사 | manga translation, quality check | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, 비즈한국[17](“웹툰 번역”, “품질 관리”로 씀), 네이버 보도자료, ZDNet Korea 기사. 원문 낱말은 [10], [11] |
| 사람 검수, 엔진 교체 | human review, engine swap | [ZDNet Korea 「자막·번역·더빙도 AI '딸깍' 하면 안 되나요?」](https://zdnet.co.kr/view?no=20261126155743)의 “번역가와 디자이너, 검수자 등”(사람 검수, 2026-12-09 열람). 엔진 교체는 찾지 못함: writing-guides 용어집, Google Cloud 「번역 모델 평가」 한국어판, 비즈한국, ZDNet Korea |
| 운영 소셜 글, 웹코믹 페이지 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 두 번째 작품, 다시 판정, 평가 자료 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 업계 사례, 다른 언어로, 견준 시스템 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 가설이나 질문, 다음 단계, 위반 글 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 그대로 승인한 글, 검수 기록이 없는 글 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 고쳐 쓴 글, 자동 교정 단계, 검수 결정 | 원문 낱말 없음(자동 교정 단계는 운영 코드의 `translate:align`, TM alignment) | 출처 없음. 찾지 못함: 2026-12-09 writing-guides 용어집, 웹 검색(번역 메모리 '정렬' 한국어 도움말). [Trados의 alignment](https://trados.com/solutions/translation-alignment)는 기존 번역 문서를 번역 단위로 맞추는 다른 작업이라 쓰지 않았습니다. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 글 수, 판정 통과율, 판정한 페이지 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 읽은 페이지, 짝 수, 텍스트만 찾은 짝 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 이미지만 찾은 짝, 공식 번역 거짓양성률 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 순서 무관, 페이지당 비용 중앙값 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 페이지당 시간 중앙값 | 원문 낱말 없음 | 출처 없음. 표의 칸과 행 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 줄에 적었습니다 |
| 정답 용어집, 앞 에피소드 용어집 | gold name glossary, prior-episode name glossary | [Google 머신러닝 용어집 한국어판](https://developers.google.com/machine-learning/glossary?hl=ko)의 '정답'(ground truth)과 위 행의 「용어집」(2026-12-09 열람) |
| chrF, COMET | chrF, COMET | [3번 참고 문헌 원문](https://aclanthology.org/W15-3049/), [2번 참고 문헌 원문](https://aclanthology.org/2022.wmt-1.52/). 지표 이름이라 원문 그대로 씁니다 |
| 처음 계획, 이유가 된 측정, 결과에 미친 영향 | 원문 낱말 없음 | 출처 없음. 표 4의 칸 이름으로 쓴 일반 낱말이고, 사전 등록에서 벗어난 점을 적는 표(Willroth와 Atherton)의 칸인 종류, 이유, 때를 한국어 일반 낱말로 옮겼습니다 |
| 결과를 적은 절, 결과를 적은 절, 그림, 표, 기간과 라이선스, 지침 파일, 첫 피드백 날짜, 마지막 피드백 날짜, 날짜 수, 합격 여부가 일치한 페이지 수 | 원문 낱말 없음 | 출처 없음. 표의 칸 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장에 적었습니다 |
| 번역 시스템, 번역 조건, 견준 번역 조건, 판정한 날, 판정 회, 실행 장치, 합격한 글, 사용한 모델, 적용한 자료 | 원문 낱말 없음 | 출처 없음. 4장과 부록 D 표의 칸 이름으로 쓴 일반 낱말이고, 뜻은 표 앞 문장과 표 아래 주. 줄에 적었습니다 |
| 운영 초안, 운영 초안 일치율, 텍스트만 거짓양성률, 페이지 이미지 거짓양성률, 빈 이미지 거짓양성률, 빈 이미지 | 원문 낱말 없음 | 출처 없음. 용어 절의 운영 초안, 거짓양성률, 페이지 이미지와 판정 조건 이름을 이어 쓴 칸 이름입니다 |
| 수정 유형, 채널마다 정한 고정 문구, 계정 표기, 업계 용어, 한국 계정 링크 | 원문 낱말 없음 | 출처 없음. 초안이 바뀐 42건을 나눈 유형 이름으로, 주석자가 붙인 유형을 한국어 일반 낱말로 적었습니다. 유형의 뜻은 4.1절의 표 아래 주. 줄에 적었습니다 |
