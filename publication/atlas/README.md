# ClinLoopAI synthetic methods package

[Manuscript](MANUSCRIPT.md) · [Study design](PLAN.md) · [Follow-up design](AMENDMENT.md) · [Status](../ROADMAP.md)

## Reproduction

Use the local research checkout and existing Python environment. Start at repository root. The portable supplement requires this checkout for imports. No inference is needed for replay.

```bash
set -eo pipefail
(cd publication/atlas && sha256sum -c SHA256SUMS)
python -B -m publication.atlas.score compare | cmp - publication/atlas/comparison.json
python -B -m publication.atlas.score large | cmp - publication/atlas/bilingual.json
python -B -m publication.atlas.review | cmp - publication/atlas/review.json
python -B -m publication.atlas.transfer | cmp - publication/atlas/transfer.json
python -B -m publication.atlas.scale
bash publication/run.sh
bash publication/reproduce.sh
```

Compare scale counts and output hashes. Durations, RSS and physical storage may change. The model runner uses the pinned local models and an exclusive output file. It refuses to overwrite calls.jsonl. A new study needs a separate run directory and an independently frozen protocol. Keep all model outputs outside care pathways.

## Data dictionary

Each compressed history line contains an obligation tuple (ordinal, site, local patient, index day, cutoff day), family name and ten unordered event tuples (site, local patient, logical key, version, recorded day, occurrence day, episode, event kind, target). See cohort.TRUTH for reference masks. A contributes 1 and B contributes 2. Scope local IDs by site. Each report line contains pair ordinal, language, form index, specialty index, exact text and expected line. bilingual.json errors group by language, expected line and predicted line with pair ordinals. All generated data include author labels. Keep them away from blinded readers.

## Independent review with fictional material only

Generate blank packets once per exercise using `python -B -m publication.atlas.blind /path/to/new-directory`. A coordinator must keep coordinator.csv private. Send only each reader's own file through an approved process. Do not supply code, figures or labels. No reader has been recruited or contacted.

Each reader sees 256 unique specialty/form renderings with identifying headers removed, eight probe reports and 32 secondary contrasts in random order. Identical excerpts can recur. Use two independent bilingual reviewers. Mark the explicit current unconditional specialist request as yes, no or unclear, give the exact source quote and explain ambiguity. Declined, purely historical and conditional plans do not qualify. Do not infer clinical necessity. Flag awkward translations and annotate them independently. The coordinator must account for removed headers when comparing lines.

Freeze each return before revealing disagreements. A third reviewer adjudicates using original excerpts without model output. Report missingness, exact agreement and agreement by language before reconciliation. Separate ambiguous cases and disagreements from reference corrections. Never change the locked results in place. The local forms confer no study approval. No patient records or identifiable reviewer information belong in this repository.

## Verification lineage

- 3f7e1ac froze the model inputs and design. ef9ad1d froze the synthetic scale and language generator.
- f5fbd05 preserved the original language and graph results and secondary contrasts.
- 9af78d7 contains the tested implementation and pinned artifacts. The selected suite passed 617 tests. Both local MCP tools responded. Both historical studies replayed with eight matching output checks. Benchmark completed with host pandas warnings about older numexpr and bottleneck. No packages changed.
- No cloud inference, new deployment, patient access, institutional participation or publication occurred.
