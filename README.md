**English** | [한국어](README.ko.md)

# en-ko-mt-llm-judge

This repository holds two studies that test whether English-to-Korean machine translation can be evaluated with an LLM judge, an LLM that marks translation errors. They cover Korean drafts of social posts from a translation pipeline that the author built and ran for the Korean team of Mantle (an Ethereum layer-2 network), and webcomic pages that have an official Korean edition and page art. The webcomic study was also measured again with the translation direction reversed, from Korean to English.

- [Technical report (PDF, v1.6)](en-ko-mt-llm-judge-technical-report.ko.pdf): in Korean
- [Results viewer](https://kyle-park-io.github.io/en-ko-mt-llm-judge/): figure, engine translations and judge results for each of the 120 webcomic pages
- [Datasheet](docs/datasheet.md): where the data comes from and its licenses

## Main findings

Whether the LLM judge can be used depended on the use. Run several times on the same day, it separated large differences between engines and pipeline steps and could put lines that contradict the art in front of a person first, but it could not be used to decide whether a single post needs human review.

- **Comparing engines**: the pass rate is the share of translations with no major or critical error. On the production social posts (Mantle official X posts the pipeline translated), the drafts the production pipeline wrote (production drafts) were compared with Claude translations redone from one instruction with no examples (zero-shot Claude). Grading the same zero-shot Claude translations on 2026-12-06 and 12-08 moved the pass rate by up to 32.3 points, so comparing runs from different days reversed the order of the two engines. Differences were therefore counted only when the minimum-to-maximum ranges of three same-day runs did not overlap between the two engines. By that rule zero-shot Claude (72.2-76.7%) passed more than the production drafts (65.4-68.4%). opus-mt (1.5-2.3%) passed less than the production drafts, the production drafts with the rules layer, and zero-shot Claude, each graded three times on the same day.
- **Effects of pipeline steps**: in three same-day runs, a step in which Claude first marks errors in its own translation and rewrites it to fix them (error-estimate and refine, Translate-Estimate-Refine) raised the pass rate of zero-shot Claude on the evaluated social posts (the table in Results below) from a three-run range of 72.2-76.7% to 84.2%, the same value in all three runs. Giving the page image with the dialogue when translating webcomic pages raised the pass rate from 75.8-78.3% to 94.2-96.7%. That gap comes from three same-day runs of the judge prompt without a name map; with the judge prompt that includes the official translation's name map, translations with and without the page image both passed 60.8%. Giving the page image to the judge doubled the share of lines edited to contradict the art that it caught.
- **Human review**: the judge did not separate production drafts that reviewers rewrote from those they approved unchanged (the 84 production drafts whose reviewer decision is on record, Fisher's exact test *p* = 0.135). Of 40 production drafts the author drew at random and graded, the author passed 39; the judge graded those 39 four times (once on 2026-12-03, three times on 12-08) and failed 8 to 11 of them in each run.
- **Limits**: the judge model comes from the same company as the translation model. The human grades come from the author alone, and only one of the 40 production drafts they cover failed, so how many failing posts the judge catches was not measured. The refined translations and the webcomic translations were not graded by a person. The translations with one line deliberately edited to contradict the art (degraded translations) were made by `claude-opus-5-5`, and no person checked that they contradict the art as intended.

The recommendation is to use the LLM judge, run several times on the same day, for comparing engines and steps and as a supporting check that shows a person the lines that contradict the art first. Before using it to cut human review, widen the human grading to include posts a person would fail.

<p align="center"><img src="docs/figures/same-day-pass-rate.svg" alt="Dot plot of the pass rate of each translation system in three same-day runs and in runs before 2026-12-08" width="644"></p>

MQM pass rate of each translation system on the production social posts. Filled blue dots are the three runs of the same judge on 2026-12-08; hollow grey dots are judge runs before 2026-12-08. The figure labels are in Korean.

## Terms

| Term | Meaning | Name in the results files |
| --- | --- | --- |
| LLM judge | `claude-sonnet-5-5` marking errors and their severity with the GEMBA-MQM prompt (Kocmi and Federmann 2023, [arXiv 2310.13988](https://arxiv.org/abs/2310.13988)) | 판정, judge |
| Major and critical errors | The MQM severities. A pass is a translation with neither | major, critical |
| Pass rate | The share of translations that pass | 통과율 |
| Production draft | The draft Claude Code wrote in the production pipeline, from a prompt carrying examples chosen from the translation memory | 운영 초안 |
| Auto-correction step | The production step (`translate:align`) that reworks a draft once more to match an approved translation whose source shares tickers, hashtags or mentions with the draft's source | 자동 교정본 |
| Zero-shot Claude | The posts translated again by `claude-opus-5-5` from one translation instruction with no examples, instead of the production prompt | 제로샷 Claude (key `claude-opus-5-5-zeroshot` in code and translation files) |
| Error-estimate and refine step | Claude first marks errors in its own translation and then rewrites it to fix them (Translate-Estimate-Refine, Feng et al. 2024, [arXiv 2402.16379](https://arxiv.org/abs/2402.16379)) | 오류 추정, 고쳐 쓰기 |
| Rules layer | A code step that applies a link map (to the Korean account's posts), a glossary and fixed phrases to a draft | 규칙 기반 후처리 |
| Round-1, round-2 and round-3 judge | Three versions of the webcomic judge prompt. Round 1 has no name map, round 2 includes a name map taken from the same episode's official translation (the reference name map), and round 3 leaves the reference name map out. The three same-day runs used the round-3 judge | `claude` (round 1), `claude-r2`, `claude-r3` |
| Degraded translation | The official Korean translation with one line edited to contradict the art, made by `claude-opus-5-5` | degraded |
| Corrected detection rate | Among all degraded pages, the share where the judge put a major or critical error on the edited line of the degraded translation and no such error on the same line of the official translation | 보정 탐지율 |

## Results

### Production social posts (English posts translated into Korean)

The posts are every Mantle official X post whose English original was published from 2026-08-20 to 12-02 (UTC) and that passed the selection steps in section 3 of the [datasheet](docs/datasheet.md), 133 in all. The first analysis code filtered out edits that only changed whitespace, and in doing so also filtered out 43 posts (2026-08-19 to 10-07) whose first draft a reviewer approved unchanged, so they are not in the 133.

chrF and COMET use as the reference the last text a person saved for the 41 posts with a reviewer record, and the first draft for the 92 posts without one, both with the rules layer applied. For the 117 posts a reviewer did not rewrite, the reference is the production draft or the production draft after the pipeline's auto-correction step (a step separate from the rules layer that reworks a draft to match an approved translation), so the production drafts score high on chrF and COMET from the start. Violation posts are posts that fail at least one of five channel checks:

- `Mantle` followed by a romanized name
- a romanized name left after '맨틀'
- `L1` and `L2` not written out as “레이어 1”
- a call to action written as “확인할 수 있습니다” instead of the channel's “확인해보세요”
- a main-account link left where the Korean account has a matching post

The pass rate is the range of three runs of the same judge on 2026-12-08.

| System | chrF | COMET | Violation posts | MQM pass rate (three same-day runs) |
| --- | --- | --- | --- | --- |
| Production draft | 97.50 | 0.9232 | 51 | 65.4-68.4% |
| Production draft + rules layer | 98.91 | 0.9259 | 14 | 62.4-68.4% |
| Zero-shot Claude (`claude-opus-5-5`) | 69.57 | 0.8784 | 43 | 72.2-76.7% |
| Zero-shot Claude + error-estimate and refine | not measured | not measured | not measured | 84.2% (all three runs) |
| Zero-shot Claude + rules layer | 70.58 | 0.8796 | 16 | not graded |
| opus-mt (`opus-mt-tc-big-en-ko`) | 54.68 | 0.7644 | 31 | 1.5-2.3% |
| opus-mt + rules layer | 55.24 | 0.7644 | 9 | not graded |

- Grading the same translations on different days moved the pass rate: zero-shot Claude passed 44.4% on 2026-12-06 and 72.2-76.7% on 12-08. Judged on different days, the production drafts (79.7% on 12-03) were above zero-shot Claude; judged on the same day, the order reversed.
- The rules layer cut the violation posts, but its judge pass rate did not differ from the production drafts.
- Adding the error-estimate and refine step passed more posts than zero-shot Claude in all three runs (exact McNemar test *p* = 0.027, 0.002, 0.041). The refined translations were not graded by a person.
- The author graded 60 posts blind to which system made each translation and to the judge's grade. The person and the judge both failed all 20 opus-mt posts. Of 40 production drafts the person passed 39, and the judge gave the same pass or fail on 77.5% of them on 2026-12-03 and 70.0-72.5% in the three runs on 2026-12-08.
- The pipeline's lineage records keep a reviewer decision for 84 production drafts (all before 2026-10-08 UTC; 68 approved unchanged, 16 rewritten). In the 2026-12-07 judge run, 72.1% of the approved and 50.0% of the rewritten passed, not a significant difference (Fisher's exact test *p* = 0.135), as predicted in a commit made after 41 of the 84 results were known and before the other 43 were judged.
- In a split made after seeing the results, the judge pass rate depended more on whether a draft went through the auto-correction step than on the reviewer's decision (first drafts 80.8%, auto-corrected drafts 46.9%, *p* = 0.002).

Sources: [`engine-comparison.md`](studies/translation-quality-evaluation/results/engine-comparison.md), [`same-day-spread.md`](studies/translation-quality-evaluation/results/same-day-spread.md), [`refine-step4.md`](studies/translation-quality-evaluation/results/refine-step4.md), [`production-drafts-grading.md`](studies/translation-quality-evaluation/results/production-drafts-grading.md), [`human-grading.csv`](studies/translation-quality-evaluation/results/human-grading.csv), [`human-vs-same-day-judge.csv`](studies/translation-quality-evaluation/results/human-vs-same-day-judge.csv) (the results files are in Korean)

### Webcomic (Pepper&Carrot, with the official Korean edition as reference)

The pages are 120 drawn evenly across episodes from the 177 pages that have text in both languages, credit pages excluded (section 2 of the [datasheet](docs/datasheet.md)). The rounds are versions of the judge prompt: round 1 has no name map, round 2 includes the same episode's reference name map, and round 3 leaves it out. The round-2 column is one judge run with the 95% Wilson interval in parentheses; the round-3 column is the range of three runs on 2026-12-08.

To see each page's English art, the lines with every engine's translation, the automatic scores and the judge results on the degraded translation on one screen, open the [results viewer](https://kyle-park-io.github.io/en-ko-mt-llm-judge/). The code that builds it is in `studies/comic-image-translation/viewer/`.

| Engine and input | Pages | Round-2 judge pass rate | Round-3 judge, three runs | chrF |
| --- | --- | --- | --- | --- |
| Claude, text only | 120 | 60.8% (51.9-69.1%) | 75.8-78.3% | 29.25 |
| Claude, page image | 120 | 60.8% (51.9-69.1%) | 94.2-96.7% | 27.81 |
| Claude, text and a name map built from earlier episodes | 120 | 87.5% (80.4-92.3%) | 80.0-80.8% | 30.67 |
| Claude, text and the same episode's name map | 120 | 93.3% (87.4-96.6%) | 79.2-80.0% | 31.54 |
| Claude, page image and the same episode's name map | 119 | 99.2% (95.4-99.9%) | 92.4-95.8% | 29.75 |
| Qwen3-VL-4B 4-bit, text only | 108 | 15.7% (10.1-23.8%) | not graded | 17.78 |
| Qwen3-VL-4B 4-bit, page image | 104 | 14.4% (8.9-22.4%) | not graded | 17.58 |
| opus-mt | 120 | 8.3% (4.6-14.7%) | 6.7-7.5% | 18.9 |

- Translations given a name map (from earlier episodes or from the same episode) passed far more often under the round-2 judge. Under the round-3 judge they passed only 1 to 6 more of the 120 pages than text alone, and paired McNemar tests on the same pages were not significant in any of the three runs. So most of the round-2 gain is read as coming from the judge knowing the reference name map.
- The page image given to the translator raised the pass rate over text alone in all three round-3 runs (McNemar *p* < 0.001 in each). The round-3 judge also failed 31.7-35.8% of the official human translation, and which judge agrees with people was not measured. Because the official translation fell short of the preset 70% pass rate, the round-3 judge is not used as the main judge and is read together with round 2 (`studies/comic-image-translation/results/r3-three-runs.md` section 3).
- To test the judge, one line per page was edited to contradict the art (degraded translation). Giving the round-2 judge the page image raised the share of pages where it put a major or critical error on the edited line and no such error on the same line of the official translation (corrected detection rate) from 22.5% (text only) to 45.0% (McNemar *p* < 0.0001). False alarms on the official translation were 20.0% for the judge given the image.
- 4-bit Qwen3-VL-4B checked whether each degraded line read correctly in English but contradicted the art. Of the 113 it answered in the expected format, none met both conditions, and no person checked them.

Sources: [`summary.md`](studies/comic-image-translation/results/summary.md), [`b1-prior-names.md`](studies/comic-image-translation/results/b1-prior-names.md), [`r3-three-runs.md`](studies/comic-image-translation/results/r3-three-runs.md)

### WIPO webtoon ("Let's Draw a Dream")

As a second work, the 20 pages of the WIPO webtoon were graded. The WIPO webtoon has no name map, so the round-1 judge prompt, which has none, was used. Pages translated with the page image passed 90.0% (18/20) and pages translated from text alone 75.0% (15/20). The paired exact McNemar test gave *p* = 0.25, so 20 pages did not separate the two. The Korean edition may be the original, so the translation direction may be reversed.

Sources: [`wipo-judge.md`](studies/comic-image-translation/results/wipo-judge.md), [`wipo-scores.md`](studies/comic-image-translation/results/wipo-scores.md), [`wipo-eye-check.md`](studies/comic-image-translation/results/wipo-eye-check.md)

### Korean to English

The same 120 pages were measured again with the official Korean edition as the source and the official English edition as the reference (2026-12-09). The page image given to the translator passed 93.3-94.2% in all three round-3 runs against 85.0-87.5% from text alone, but the paired test was below *p* = 0.05 in only one of the three runs. The page image given to the round-1 judge raised the corrected detection rate from 31.9% to 55.5% (McNemar *p* < 0.0001).

Source: [`ko-en/summary.md`](studies/comic-image-translation/results/ko-en/summary.md)

## Repository layout

| Path | Description |
| --- | --- |
| `en-ko-mt-llm-judge-technical-report.ko.pdf` | Korean technical report PDF (v1.6) |
| `docs/datasheet.md` | Where the evaluation data comes from, what it contains, how it was collected and its licenses |
| `docs/sources.md` | The source term and the reference for its Korean rendering, for each term and table column name in the report (in Korean) |
| `docs/figures/` | Result figures (SVG) |
| `model-decisions.md` | Model candidates compared at each step, their measurements, costs and the option chosen (in Korean) |
| `src/translation_pipeline/` | Code shared by both studies, such as the judge prompt (`grading.py`) and the Claude Code CLI call (`claude_cli.py`) |
| `studies/translation-quality-evaluation/` | Code and aggregate results (`results/`) of the social post study |
| `studies/comic-image-translation/` | Pages (`cases/`), code and results (`results/`) of the webcomic study, and the code that builds the results viewer (`viewer/`) |
| `tests/` | Tests for the code |

## Requirements

- Python 3.12 and [uv](https://docs.astral.sh/uv/) 0.13.12, both pinned in `pyproject.toml`. 3.12 is the only Python version where `unbabel-comet` 2.2.7 installs from wheels.
- `uv sync` installs about 5.7 GB (PyTorch, Transformers, COMET). The COMET model `Unbabel/wmt22-comet-da` adds 2.2 GB and `Helsinki-NLP/opus-mt-tc-big-en-ko` 403 MB.
- Measured on a desktop with an NVIDIA GTX 1660 SUPER (6 GB) under WSL2. opus-mt translated 133 posts in 81 s on the GTX 1660 SUPER.
- The Claude engine and judge run through the Claude Code CLI (`claude -p`) on a subscription; no API key is read. The CLI version and the system prompt the CLI adds are not pinned, and no sampling temperature is passed to the CLI (`src/translation_pipeline/claude_cli.py`; the social-post judge uses `CLAUDE_ARGS` in `studies/translation-quality-evaluation/grade_production_drafts.py`), so compare the pass rate of a rerun judge against the minimum-to-maximum range of the three same-day runs in the results tables.

## Reproducing the results

These commands run from this repository alone. They call no model and rebuild the result tables from the committed CSV files.

```bash
uv run python studies/comic-image-translation/summarize.py      # round-2 column and chrF of the webcomic table -> results/summary.md
uv run python studies/comic-image-translation/r3_summary.py     # round-3 three-run column of the webcomic table (printed)
uv run python studies/comic-image-translation/c2_summary.py     # Korean to English -> results/ko-en/summary.md
```

The source posts and per-post grades of the social post study come from a production account and are not published; the aggregate tables and the code that made them are. The commands below need the git-ignored `.work/` folder holding the source posts and the unpublished channel rule files (`studies/translation-quality-evaluation/rules/`).

```bash
uv run python studies/translation-quality-evaluation/score_translations.py   # chrF, COMET and violation posts of the social post table
uv run python studies/translation-quality-evaluation/measure_standard.py     # channel-standard violations in drafts, drafts with the rules layer and published posts
```

- The committed `summary.md` predates five judge files committed after it (`judge-detection-r2-prior.csv`, `-r2-prior-new.csv`, `-r2-seed.csv`, `-r3.csv`, `-r3-seed.csv`), so rerunning `summarize.py` adds rows to its tables: the round-2 earlier-episodes name map row, the row that adds new name renderings (`claude-text-prior-new`), the two SEED rows (`seed-base`, `seed-lora`) and the rows of the first round-3 run. The chrF of the earlier-episodes name map row (30.67) is for now only in `b1-prior-names.md`.
- The fine-tuned LoRA adapter is not included, so rebuilding the fine-tuned translations means training again with `finetune_seed.py`.
- Grading the 133 social posts once cost $2.66 to $3.14 at the API-equivalent prices the CLI reported (2026-12-03 and 2026-12-07).

## Models used

These are the external models the studies call or load. One model was fine-tuned: a LoRA adapter on HyperCLOVAX-SEED-Text-Instruct-1.5B.

| Model | Role | License |
| --- | --- | --- |
| `claude-opus-5-5` | Production drafts from 2026-10-08, zero-shot Claude, error-estimate and refine, webcomic translation, making degraded translations | Anthropic commercial terms |
| `claude-sonnet-5-5` | LLM judge, speech-bubble reading (OCR), reading the WIPO pages | Anthropic commercial terms |
| [`Helsinki-NLP/opus-mt-tc-big-en-ko`](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-ko) | Open MT engine | CC-BY-4.0 |
| [`Qwen/Qwen3-VL-4B-Instruct`](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) | Open vision-language model for webcomic translation, speech-bubble reading, judging and checking degradations (4-bit) | Apache-2.0 |
| [`naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B`](https://huggingface.co/naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B) | Fine-tuning test for webcomic translation (4-bit, LoRA) | [`hyperclovax-seed`](https://huggingface.co/naver-hyperclovax/HyperCLOVAX-SEED-Text-Instruct-1.5B/blob/main/LICENSE) |
| [`PaddlePaddle/PP-OCRv5_server_det`](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_det), [`PP-OCRv5_server_rec`](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_rec) | Speech-bubble reading | Apache-2.0 |
| [`florence-community/Florence-2-large`](https://huggingface.co/florence-community/Florence-2-large) (the official transformers conversion of `microsoft/Florence-2-large`) | Speech-bubble reading | MIT |
| [`Unbabel/wmt22-comet-da`](https://huggingface.co/Unbabel/wmt22-comet-da) | COMET metric | Apache-2.0 |

Production drafts before 2026-10-08 used the model set in the operator's Claude Code settings. The commit that pinned the model in the production repository on 2026-10-08 carried that setting over as `claude-opus-5-5[1m]` (the [`[1m]`](https://code.claude.com/docs/en/model-config) suffix selects the 1M-token context window). Whether drafts back to 2026-08-19 used the same setting was not checked.

### Choice at each step

These lines give the option chosen at each step. The candidates, measurements, costs and licenses behind them are in [`model-decisions.md`](model-decisions.md) (in Korean).

- **Speech-bubble reading:** Claude. Qwen3-VL-4B (4-bit) had a similar order-aware CER (0.285 against 0.291) but gave no well-formed answer on 9 pages and was 8 times slower. Florence-2 and PP-OCRv5 were above 0.4.
- **Translation engine, production social posts:** Claude. opus-mt passed 1.5-2.3% of posts in the three same-day runs, against 65.4-68.4% for the production drafts and 72.2-76.7% for zero-shot Claude. The order of the two Claude translations changed with the judging day, so it was left open.
- **Translation engine, webcomic:** Claude with the page image, which passed 94.2-96.7% of pages against 75.8-78.3% for text only. The three open models did not reach a usable pass rate.
- **Added steps:** error estimate and refine was adopted (84.2% against 72.2-76.7%, McNemar *p* 0.002-0.041). The previous-episode name map was cut back, as it differed from text only by 1-6 pages (*p* 0.15-0.77).
- **Rule-based post-processing:** kept for every engine. It cut the posts breaking channel rules (51 to 14 for the production drafts) but did not raise the judge's pass rate.
- **Judge model:** `claude-sonnet-5-5`, run three times on the same day and read as a range, and not used to decide whether a single post needs review. It agreed with human grading on 80.0-85.0% of 60 posts.
- **Image check:** Claude with the page image, as a check shown before human review. The corrected detection rate rose from 22.5% to 45.0% in round 2, with false positives of 20.0-44.2% on the official translation.

## License and citation

Code is MIT, and results, tables and engine translations are CC-BY-4.0. The WIPO webtoon files are CC-BY-3.0-IGO: `studies/comic-image-translation/cases/wipo/`, and the `wipo-*` files and `translations-wipo/` folders under `studies/comic-image-translation/results/` and `studies/comic-image-translation/results/ko-en/`. `REUSE.toml` gives the SPDX identifier for each path ([REUSE](https://reuse.software/)).

The webcomic pages come from Pepper&Carrot by David Revoy (CC BY 4.0) and the WIPO webtoon "Let's Draw a Dream" (CC BY 3.0 IGO), credited in [`studies/comic-image-translation/cases/README.md`](studies/comic-image-translation/cases/README.md).

The author is Jungho Park. en-ko-mt-llm-judge is exported from the private source repository where development takes place. To cite it, use `CITATION.cff` (GitHub shows it as "Cite this repository").
