# ClinLoopAI evidence-transfer study

[Technical manuscript](MANUSCRIPT.md) · [Editable draft](manuscript.docx) · [Figure](figure.pdf) · [Clinical study proposal](REVIEW.md) · [Every paired result](results.json)

**Decision — hold high-impact clinical submission.** The strongest candidate contribution is that a correct target can conceal a withdrawn supporting path. The relevant baseline is the same complete-source check applied to a relational system. There was no graph-specific target advantage. This is a controlled demonstration of a failure mode, without an independent prevalence estimate or verified clinical benefit.

The [local design](LOCK.md) and [expected outcomes](design.csv) precede the [experiment](experiment.py). The [guard](guard.py) is isolated and expects an independently trusted sender digest. Generating a matching digest from the received packet defeats the test. A production design would require authenticated, atomic, fresh inventories, privacy review, independent provenance, stable source keys, version reconciliation and an auditable resolution process. No real records or production modifications.

Run from the research checkout.

```bash
(cd publication/transfer && sha256sum -c SHA256SUMS)
python -B -m publication.transfer.experiment | cmp - publication/transfer/results.json
python -B -m pytest -q -p no:cacheprovider publication/transfer
bash publication/run.sh
```

The supplement includes the publication modules used for the experiment. Full historical replay and the broad test suite need the complete local repository. The original frozen model experiments were replayed without new inference. In the earlier model study 144 requests represented 24 translation pairs, with 34 positive line labels. The anchored arm recovered 2 and missed 32. Additional review affected 42 of 48 reports. Only 2 of 22 raw edges qualified. Twenty of 144 responses failed generation or structural checks. Model failures, template overlap and missing identity links remain unresolved. See [previous evidence](../ROADMAP.md). These counts do not enter the transport comparison.

## Literature record

Targeted PubMed searches on 2026-12-27. Five results per query were screened by identifier for relevant comparators. Two selected records were checked by PubMed metadata. Search terms were public. No systematic or bilingual literature review, citation-network search, full-text evidence synthesis or priority assessment. No claim that inventory reconciliation itself is new.

- `("test results" OR "abnormal screening") AND follow-up AND randomized AND electronic` returned 37815566, 39898371, 27522233, 29938789, 30948284. Selected [Atlas et al.](https://pubmed.ncbi.nlm.nih.gov/37815566/), [10.1001/jama.2023.18755](https://doi.org/10.1001/jama.2023.18755) for controlled follow-up evaluation.
- `EHR discontinuity misclassification` returned 37026443, 35357470, 29283893, 35878784, 37597260. Selected [Lin et al.](https://pubmed.ncbi.nlm.nih.gov/29283893/), [10.1097/EDE.0000000000000794](https://doi.org/10.1097/EDE.0000000000000794) for source completeness.
