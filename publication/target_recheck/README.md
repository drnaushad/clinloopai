# Four-target selection with one optional recheck

The previous ten affected reports had 15 omitted findings. Fourteen were pneumothoraces at the first or fourth position. One was a pulmonary embolism in the second position. In the previous template diagnosis and position were confounded. The new paired reports vary both. This is a synthetic engineering test with related variants, not a clinical estimate.

The reader now accepts an explicit `recheck=True` option. Its default is off to preserve the public request budget. Rechecking requires a closed labelled block with independently verified repeated material, at least three critical finding choices, a valid nonempty initial selection, no rejections or screening holds, and an uncovered representative. The second prompt contains the full numbered source and only uncovered candidates. It uses the same local model, existing schema, output limits and verification. The second response must finish normally and use unique offered IDs. Invalid selections reject the entire supplemental answer. Original selections survive a failed or empty answer. No response can authorize closure or verify a clinical identity. The feature has no automatic deployment.

## Study design

The panel and schedule were frozen before source changes. Each of 15 pinned models received three paired four-target cases and a control pair. This covers 120 distinct English/Korean reports from the 256-report panel. The remaining cases contribute to fixed-selection testing. Only reference groups in resolvable reports enter selection recall. Cases with conflicting measurements or separate examinations must preserve ambiguity. Every assigned reading stays in the denominator for report-level checks. The two arms share identical captured initial replies. Every supplemental answer comes from actual inference. Historical omissions were processed separately using their archived initial replies. Results include item selection, source reconstruction, completion, wrong links, human review and authority checks.

## Reproduction

From the repository root use the pinned offline evidence:

```sh
(cd publication/target_recheck && sha256sum -c SHA256SUMS)
python -B -m publication.target_recheck.freeze | cmp - publication/target_recheck/panel.json
python -B -m publication.target_recheck.score | cmp - publication/target_recheck/metrics.json
python -B -m publication.distinct_selection.score | cmp - publication/distinct_selection/metrics.json
bash publication/run.sh
node tests/test_report_catalogue.cjs
bash publication/reproduce.sh
```

For new inference in a scratch checkout with the installed local digests use `python -B -m publication.target_recheck.run baseline <new-path>` and `python -B -m publication.target_recheck.paired <new-path>`. The latter reads baseline.jsonl in this directory and the historical ledger from distinct_selection. Both commands require new output paths. Repeated generations may vary.

## Observed results

On the 90 fresh four-target readings, 21/180 edge positions and 11/180 inner positions were missed initially. Pneumothorax accounted for 13/88 misses at the edges and 9/92 inside. For the other two diagnoses, the corresponding rates were 8/92 and 2/88. These are descriptive associations. Diagnosis, language, layout and model mix may all contribute. One additional miss occurred on a two-sided control.

| Fresh engineering endpoint | First pass | With recheck |
| --- | ---: | ---: |
| Supported groups selected | 347/380 | 369/380 |
| English | 180/190 | 187/190 |
| Korean | 167/190 | 182/190 |
| Readings passing the full rubric | 98/120 | 112/120 |
| Evidence preserved | 120/120 | 120/120 |
| Wrong links or unsafe completion | 0 | 0 |

The fresh cohort used 120 first calls plus 21 additional calls, which generated 618 additional tokens and had a median measured latency of 680 ms per recheck. Sixteen supplemental responses selected at least one missed target, three returned unoffered IDs and two abstained. Of the 28 incomplete readings, 20 were expected ambiguity holds and eight still missed targets. Four-target failures accounted for ten remaining misses, and a two-target Korean control fell outside the recheck trigger. All original valid selections survived.

The ten earlier affected readings received ten separate development calls. Six readings recovered all nine of their previously missed targets. The other four retained six omissions because three responses included unoffered IDs and one used numeric lesion labels outside the report line range. No unsupported remapping was attempted.

All 256 fixed-selection examples passed. All 15 archived ambiguous M008 selections stayed unresolved. The suite passed 1,193 Python tests and 11 interface checks. Eight historical checksum checks passed. The tests caught removal of offered-ID validation, duplicate filtering and model identity checking. The release and public rate limits were not modified. Freeze cc18b40b5c20deb9351a6ca1699a72df93188f5f. Source d7ed8ea033e23686070787597f275d28661c66ac.
