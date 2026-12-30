# Bilingual catalogue evidence audit

Baseline d39c8b6b87f2209b8846e70ad9c1f01202c49f18. Panel freeze ad325ff94975f49cdcf1fedacb8fc5e822b4d0ec. Final verifier ab224fe04c48d029a298d3540b2a249e14e88b6f. Local research only.

## Live incident

The 15 HTTP 200 readings concerned one synthetic M008 report. The minimized live-audit.json preserves selections reconstructed from returned items and proposed review passages, plus the original response file digest. This is selection replay, not fresh live inference. Span 4 (84–192) describes a left frontoparietal convexity lesion with thickness about 9 mm and span 11 (383–436) describes left convexity acute SDH with 9 mm and a separate 4 mm shift. Matching attributes suggest related wording but cannot establish unique lesion identity. No explicit common label. Thirteen selected both, triggering unresolved_identity on span 11. MedGemma2 e4b and Llama 3 selected only span 11. The deterministic check still found span 4. All remain review-only. The model prompt allows a single repeated statement, so omission alone does not establish model misunderstanding.

## Repair and results

Source-line uniqueness filtering previously hid exact repeated lines before model selection. Section anchors now require adjacent unique findings and summary contexts, two verbatim statements, one explicit matching label and assertion checks. Unsupported repeats and over-limit lines remain visible. Separate review_context explains omitted vs selected evidence and links comparison passages by category and span without verifying lesion identity. No automatic closure or public deployment.

Eight authored fictional reports (four matched scenarios), 15 digest-pinned local models. All 150 calls stopped normally. 120 initial calls, 90 exact prompt reuses, 30 new calls for changed repeat prompts. One run per distinct input, no tuning. All 120 candidate results reproduced offline.

| Engineering check | Baseline | Candidate |
| --- | ---: | ---: |
| Expected behavior | 88/120 | 118/120 |
| English and Korean separately | 44/60 each | 59/60 each |
| Exact labelled repeats | 0/30 | 30/30 |
| Distinct opposite sides | 28/30 | 28/30 |
| Correctly withheld ambiguous or conflicting | 60/60 | 60/60 |
| Both spans preserved including review | 90/120 | 120/120 |
| Empty yet marked complete | 12 | 0 |
| Marked incomplete | 80 | 62 |

MedGemma 4B emitted only source 2 for both distinct reports. Left-sided pneumothorax remained in review. No unsupported credit or retry. The two errors are model omissions. The other 60 incomplete cases are expected safeguards. The unsafe counter is narrow (source mismatch, forbidden authority or unsafe reconciliation). Empty completions are separately counted failures. These correlated examples cannot estimate clinical performance or prove generalization. Public gateway accepts fixed cases only.

## Verification

12 original RED tests. Final 139 focused catalogue tests included in 1,154 passing Python tests, 11 Node checks. The initial replay mismatch on experiments_collab/traces.json (3fd8089d20375bc8efa55bf28389ebde63703bae54872bfd99d0377f63b43e8e) affected only added display metadata. Moving it outside evidence restored the original 419ca75f885dc104fe08986d429b25726c6f98feebf86771fc8db11e0f3809ec. All eight historical checksums and benchmark execution passed. No historical files edited.

From the final checkout run:

```sh
(cd publication/identity && sha256sum -c SHA256SUMS)
python -B -m publication.identity.replay
python -B -m publication.identity.score | cmp - publication/identity/metrics.json
node tests/test_report_catalogue.cjs
bash publication/run.sh
bash publication/reproduce.sh
```

For new inference use collect.py as a module at the freeze commit with a new output path, then candidate.py at the final commit with that baseline path and a second new path. Requires existing pinned local Ollama models. Fresh generations may differ.
