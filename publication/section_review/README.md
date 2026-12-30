# Bilingual evidence linking verification

The last public release used one fictional case, M008, for all 15 model calls. Both the findings and conclusion described a left-sided acute subdural finding with a 9 mm measurement. Thirteen models selected both spans. MedGemma2 e4b and Llama 3 selected the conclusion alone, and the verifier surfaced the findings passage independently. The source contains no explicit identifier tying both passages to the same target. All 15 selections still reproduce an incomplete verification with one retained span and one review span. Separately, each reading requires human review even when transcript processing is complete. The replay uses the actual returned selections archived in `live-audit.json`.

The earlier reader could corroborate an isolated labelled repeat, but it missed repeats when a findings or impression section contained several labelled lines. It could also screen indented copies before the two source positions were reconciled. The repaired reader indexes intact labelled lines in a closed findings and impression block. The impression can reorder or omit labels, but every repeated line must agree exactly apart from outside horizontal whitespace. Changed measurements, new labels, extra headings, qualifier or revision markers, and ambiguous aliases defeat this proof. Both positions still pass existing full-document assertion checks. Each group requires at least one valid selected member. The verifier preserves the original spans, never marks lesion identity as verified, and never permits closure.

## Results

| Predefined engineering check | Baseline | Repaired |
| --- | ---: | ---: |
| Expected behavior with fixed selections | 32/64 | 64/64 |
| Expected behavior with actual model outputs | 30/60 | 51/60 |
| English with actual model outputs | 15/30 | 26/30 |
| Korean with actual model outputs | 15/30 | 25/30 |
| Exact eligible passages preserved with actual outputs | 53/60 | 60/60 |
| Incomplete actual readings | 51/60 | 31/60 |
| Unavailable actual readings | 1/60 | 0/60 |
| Unsupported supporting-span links or unauthorized closure | 0 | 0 |

All 90 local inferences ended normally. This includes 60 baseline inputs and 30 changed candidate prompts. On one baseline report MedLlama 2 returned out-of-range source IDs and its result was unavailable. The repaired arm correctly held 22 ambiguous or conflicting readings and kept all evidence for nine model omissions visible. The nine omissions affected MedGemma 4B, EXAONE 4.5 33B, Qwen 3.5 4B, EXAONE 3.5 7.8B and Llama 3.1. Each selected one group repeatedly or skipped a separate finding. No unsupported credit was awarded and no model was tuned against the panel.

All 1,164 Python and 11 interface tests passed. The historical benchmark and eight frozen checksums passed. The new tests caught both targeted mutations, which disabled rejection of changed statements and bypassed review for omitted evidence. Freeze commit `60c7e27f9f37971bd703233182fb720ceb672ba2`. Verifier commit `0df84d8318c24bbd0cf927757ab7ab115cad6da4`.

## Evidence and reproduction

The panel was committed before the correction. It contains 64 fictional reports across eight layout and identity families with paired Korean and English text. Fixed selections isolate verification from model behavior. The 15 installed models each received four reports. Assignments were frozen in `run.py`. Baseline and candidate use the same assignments and adapter settings. Changed prompts were regenerated once. Unchanged prompts reuse the exact saved response with a matching prompt hash. These related synthetic reports measure specific engineering behavior and do not estimate clinical performance.

From the repository root run:

```sh
(cd publication/section_review && sha256sum -c SHA256SUMS)
python -B -m publication.section_review.score | cmp - publication/section_review/metrics.json
python -B -m publication.identity.replay
bash publication/run.sh
node tests/test_report_catalogue.cjs
bash publication/reproduce.sh
```

For a new controlled inference run, use `python -B -m publication.section_review.run baseline <new-path>` and `python -B -m publication.section_review.run candidate <new-path>` in a separate checkout with the existing pinned Ollama models. The second stage reads the baseline at `publication/section_review/baseline.jsonl`. Model generations may differ. The public deployment was left at the previously verified release.
