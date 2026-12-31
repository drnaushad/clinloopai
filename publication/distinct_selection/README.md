# Distinct finding selection on fictional reports

All nine omissions in the preceding bilingual model comparison involved two proposals for the same verified repeat group. In every case the model passed over a separate finding. Five models accounted for the nine errors. The earlier verifier correctly retained the omitted evidence for review. It did not count both proposals as separate findings.

The candidate reader shows one choice per proven repeat group. The full numbered report still includes all source passages. Two independently verified passages with a bounded findings-to-impression link are required before a redundant choice can be removed. Separate targets remain separate choices. A verified alias can still be selected by its original source ID, and its original location is preserved. Unselected groups stay in review. A duplicate, negation, contradiction or uncertain reference gains no authority from the shorter list. When there are no proven repeats the prompt is byte-identical to the prior prompt. The historical M008 report remains incomplete for all 15 saved selections.

The fictional panel was frozen at `abf5999ad22ca212c60f34c22a1fc58cc440ede6`. The candidate source was committed at `f9505d9882b5f7b7448109e1dbba3fb6edfe03e8`. The 128 reports are paired across eight report structures and eight variants. Each installed model received two repeat-containing English/Korean pairs and one control pair. The same pinned model and cases were used for both arms. Only responses to identical prompts were reused. Each distinct input was generated once and no evaluation result was used to tune the candidate. Counts describe authored synthetic engineering examples and are not clinical estimates.

## Results

| Frozen engineering measure | Baseline | Candidate |
| --- | ---: | ---: |
| Fixed-selection checks passed | 128/128 | 128/128 |
| Actual paired reading checks passed | 71/90 | 78/90 |
| English reading checks passed | 34/45 | 40/45 |
| Korean reading checks passed | 37/45 | 38/45 |
| Distinct supported finding groups selected | 180/204 | 189/204 |
| Redundant model proposals | 62 | 0 |
| Readings preserving all expected source passages | 88/90 | 88/90 |
| Unavailable readings | 2 | 2 |
| Unsupported links or unauthorized closures | 0 | 0 |

The 150 actual local calls comprised 90 original and 60 changed prompts. The 30 identical prompts reused the exact original response. All calls stopped normally. Two EXAONE 3.5 7.8B control responses produced out-of-range span IDs. Both were refused in both arms. The 60 matched changed prompts generated 4,482 tokens with the baseline and 3,166 with the candidate.

Eleven previous failures recovered and four previously passing readings regressed. Qwen 3.8 27B missed a finding present only in Findings in both languages. DeepSeek R1 32B missed two distinct findings in each language in an indented four-target case. All 15 residual omitted groups occurred on four-target reports and remained in review. These case-level differences are preserved in the raw ledgers and were excluded from prompt development.

The 1,176 Python tests and 11 interface tests passed. The original benchmark and its eight checksum checks passed. Both targeted mutations were detected by the new tests. One retained redundant choices and the other removed a distinct candidate.

## Reproduce

From the repository root:

```sh
(cd publication/distinct_selection && sha256sum -c SHA256SUMS)
python -B -m publication.distinct_selection.freeze | cmp - publication/distinct_selection/panel.json
python -B -m publication.distinct_selection.score | cmp - publication/distinct_selection/metrics.json
python -B -m publication.section_review.score | cmp - publication/section_review/metrics.json
bash publication/run.sh
node tests/test_report_catalogue.cjs
bash publication/reproduce.sh
```

`metrics.json` contains case-level failures and aggregate results. `baseline.jsonl` and `candidate.jsonl` preserve raw generations or exact prompt replay references along with model digests and verifier responses. To regenerate actual outputs, invoke `python -B -m publication.distinct_selection.run baseline <new-path>` and then `python -B -m publication.distinct_selection.run candidate <new-path>` in an isolated checkout with the already installed models. The second stage reads the baseline from `publication/distinct_selection/baseline.jsonl`. Actual generations may differ. The fixture and tested verifier were kept local.
