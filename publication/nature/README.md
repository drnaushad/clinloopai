# ClinLoopAI N01–N10 checkpoint • 26 December 2026

**Hold submission and clinical activation.** This is a synthetic methods package. [Manuscript](MANUSCRIPT.md) · [Figure](comparison.pdf) · [Verification](verification.json)

|Phase|Local evidence|Open requirement|
|---|---|---|
|N01|[PubMed search](literature.json) and [prior art](RESEARCH.md)|Independent broader review including Korean databases, full texts and novelty assessment|
|N02|[Formal contract](RESEARCH.md), [executable graph](graph.py), reference join|Proof assumes closed identity partitions, explicit parent versions and complete input|
|N03|[2,000 generated trajectories](reference.py) and [language probe](probe.json)|Only 25 intervention patterns with 20 specialty labels. No independently authored clinical corpus|
|N04|[Scoped review candidate](language.py), preserved earlier readers|Eight missed positives and four unavailable readings. Two prior correct mentions lost. Withhold promotion|
|N05|[Replay](graph.json), [initial](first_mutations.json) and [isolated mutations](mutations.json)|External data completeness and trustworthy source identity remain assumptions|
|N06|[Actual 15-reader evidence](raw.jsonl), two-vote review test|13/16 extra suggestions incorrect. No beneficial adaptive routing established|
|N07|[Controlled comparisons](outcomes.json), [design](PROTOCOL.md)|Graph and language experiments are separate. Clinical comparison and end-to-end model pipeline unqualified|
|N08|[Paired scoring](score.py), source and output hashes|Independent statistical review, multiplicity strategy and larger unseen families|
|N09|[Human study plan](HUMAN_STUDY.md) and [balanced schedule rehearsal](schedule.json)|Zero clinicians enrolled. Needs independent case creation, host decisions and actual sessions|
|N10|[Manuscript](MANUSCRIPT.md), figures, data and code supplement|No submission. Requires accountable authors, declarations, rights review, external verification and publication approval|

## Replay

From the research checkout with its existing Python environment, run the commands below. The package depends on the ClinLoopAI repository at 1cfad9943cf3135852261e084c4265a91537cf31. The ZIP is a supplement. Check SHA256SUMS in publication/nature first. Replay never contacts a model.

```bash
set -eo pipefail
(cd publication/nature && sha256sum -c SHA256SUMS)
python -B -m publication.nature.reference | sha256sum
python -B -m publication.nature.graph_eval | cmp - publication/nature/graph.json
python -B -m publication.nature.score | cmp - publication/nature/outcomes.json
python -B -m publication.nature.mutations | cmp - publication/nature/mutations.json
python -B -m publication.nature.simulation | cmp - publication/nature/schedule.json
bash publication/run.sh
bash publication/reproduce.sh
```

Compare the generator stream with reference.sha256. The delivered compressed trajectories contain authored gold labels. Never give this file to blinded reviewers. The figures and raw inference programs are generators, excluded from routine replay. Use a separate fresh research directory for future inferences. The model runner refuses to replace the raw log. Names are Ollama tags bound to local artifact digests from experiments_collab/installed.json.

## Decision for authors

Consult [Nature Machine Intelligence scope](https://www.nature.com/natmachintell/aims) and [Nature reporting and availability policies](https://www.nature.com/nature/editorial-policies/reporting-standards) before selecting the article type. The demonstrated contribution is an auditable engineering stress test. No novel general reasoning algorithm, clinical accuracy, superiority, improved patient outcome or broad applicability is established.

Before any submission, secure independently authored evidence, establish data and code sharing rights including model output terms, archive the exact source with a stable identifier, rerun on a clean system, verify the literature and numerical claims, and complete authorship, contribution, conflicts, funding and AI-use statements. No manuscript or data have been sent externally.
