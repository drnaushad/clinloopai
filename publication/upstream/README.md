# Upstream omission and independent review

[Manuscript](MANUSCRIPT.md) · [Controlled study handoff](EXTERNAL.md) · [Protocol freeze](LOCK.md) · [Totals](totals.json) · [Receipt](receipt.json)

**Scope.** Isolated synthetic artifact. Zero externally verified participant outcomes. Zero independent replication receipts. Neither passing tests nor replaying in a second runtime confers external approval. All controls relate to the same 144 constructed source cases. The 864 condition assignments are not independent observations.

[Author forms](authors/) are the only material for case authors. The [rehearsal](practice.md) is internal and unblinded. The [scorer](study.py) is limited to two practice labels. The external study needs separate custodian-controlled data and registration. No participant collection is enabled.

## Public search record, 28 December 2026
Targeted PubMed lookup with public terms only. The first two searches, `("fictional" OR "fictitious") AND ("clinical vignettes" OR "clinical cases") AND (Korean OR Korea) AND physicians` and `"fictional" AND "follow-up" AND "radiology reports" AND synthetic`, returned zero matches. A broader query, `Korean clinical vignettes artificial intelligence`, returned four records. Metadata screening did not establish the required combination of original clinician authorship, bilingual version histories, fictional provenance, rights and independent adjudication for this endpoint.

- [PubMed 37847666](https://pubmed.ncbi.nlm.nih.gov/37847666/) • [10.1093/jamia/ocad201](https://doi.org/10.1093/jamia/ocad201) • prognosis interface.
- [PubMed 40873376](https://pubmed.ncbi.nlm.nih.gov/40873376/) • [10.3348/kjr.2025.0240](https://doi.org/10.3348/kjr.2025.0240) • immediate reporting in pediatric radiology.
- [PubMed 41913972](https://pubmed.ncbi.nlm.nih.gov/41913972/) • [10.3340/jkns.2026.0057](https://doi.org/10.3340/jkns.2026.0057) • spine surgery review.
- [PubMed 42613010](https://pubmed.ncbi.nlm.nih.gov/42613010/) • [10.30773/pi.2025.0330](https://doi.org/10.30773/pi.2025.0330) • physician reliance in psychiatric assessment.

This was not a systematic search, full-text eligibility assessment or demonstration of absence. [Earlier external cases](../validation/README.md) had no positive examples of the endpoint. [Nature Medicine scope](https://www.nature.com/nm/aims) motivates a human-health impact test. This team has no evidence that a particular journal will accept this work.

## Local replay
Use Python 3.11 and Node.js 22 from the research checkout or extracted package root. No credentials, network or clinical connections.

Run `bash publication/upstream/verify.sh`. The first replay compares aggregate counts. The JavaScript check compares every decision and exact path. The Python tests verify every stored input and output plus fail-closed cases. This is a reproducibility package with visible answers. Never distribute this package to independent authors or blinded study participants.
