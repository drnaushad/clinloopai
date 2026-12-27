# When missing corrections restore obsolete evidence in clinical follow-up systems

**Technical report for independent review • ClinLoopAI • Fictional events only**

## Abstract

A system can identify the right follow-up target while citing an invalid chain of evidence. We constructed 144 paired transfers of versioned events to test whether support survived loss of corrections and conflicting records. The receiving system credited 72 paths absent from the complete source. Target-level scoring exposed only 36 of these errors. Comparing distinct row counts by logical key left 12 spurious paths. Comparing content inventories and withholding discrepant keys removed all 72 while retaining 168 of 204 valid paths. Holding every discrepant packet retained 60. The scoped and blanket policies both flagged 108 packets. An upstream omission defeated the safeguard. These are finite software tests under an assumed trustworthy inventory. Clinical effectiveness remains unknown.

## Rationale

Consider a fictional patient with two sampling episodes for one finding. The first report is withdrawn. A separate, valid report still supports the same finding. A receiver missing the withdrawal may show the right target while presenting the withdrawn report as evidence. A clinician inspecting that report could be given a misleading rationale. We ask how to detect this disagreement before presenting evidence for review.

Lin et al. examined recording gaps due to care outside an electronic record system [1]. Atlas et al. evaluated actual completion of overdue follow-up in a randomized trial [2]. The present work concerns a narrower failure during transfer. Upstream missing care, transport failure and patient outcomes require different study designs.

## Methods

The local specification was committed before implementation at 0d44a3fc58f0c8e37085fbd843cc1fe16f953888. We crossed 12 prespecified families with three affected stages, presence of a separate supporting pathway for the same target and presence of a second intact target. The families included intact and duplicate controls, a missing fact, omissions of voids, conflicts, unknown versions, target reassignments and late corrections, equal-count substitutions, added conflicts, stale losses and intact withdrawals. This gives 144 transfers with 216 target opportunities. The design deliberately overrepresents failure. There are no patient or human participant observations.

A path consists of one target and three exact logical-key and version pairs for performance, reporting and review. A proof requires two explicit parent references, matching target and chain, eligible action and episode, and knowledge of each parent by the child's event day. An unknown version blocks the key. A conflicting highest revision blocks support. Versions are ordered integers in this simulation. No assumption about ordering opaque external identifiers is warranted.

The sender supplies the scope and sorted distinct SHA-256 digests of canonical event records for each logical key. The experiment supplies a trusted digest of that inventory separately in memory. Four paired conditions use the received packet directly, compare distinct counts per key, hold all records on an inventory difference, or hold only keys with mismatched contents. Holds indicate reconciliation work. No arm can close care. We repeated the scoped comparison with an existence join and SQLite. SQL checks supported targets, while the constructed reference checks exact paths. We also reversed and duplicated receipt order without adding cases.

**Why the scope matters.** Under a trusted complete inventory, collision-free encoding for these inputs, fixed context and strictly key-local revision selection, every retained key has its full original set of distinct revisions. Its selected revision is therefore unchanged. Every surviving path uses only such keys, so it must also exist in the full source. Withholding only the missing revision would break that argument. A global exception, cross-key supersession or unmodeled alias would require a different dependency contract.

## Results

| Policy | Spurious paths | Valid paths retained / 204 | False target support | Valid targets withheld / 174 | Packets flagged / 144 |
|---|---:|---:|---:|---:|---:|
| As received | 72 | 180 | 36 | 12 | 0 |
| Count by key | 12 | 168 | 6 | 18 | 96 |
| Hold entire packet | 0 | 60 | 0 | 126 | 108 |
| Hold changed keys | 0 | 168 | 0 | 18 | 108 |

![Figure 1. Support errors and preserved evidence across identical transfers.](figure.png)

Of 72 spurious paths, 36 were concealed by another valid path to the same target. The 12 count-check failures were equal-count substitutions. The scoped policy retained 108 more valid paths than the whole-packet hold. It still withheld 36 valid paths, including 12 where only a stale version was lost. Flag counts did not decrease versus blanket holding. No inference about clinician workload follows. All scoped results agreed with the prespecified construction and relational checks. In the separate upstream counterexample, both the source and inventory lacked a withdrawal. The inventory matched and the obsolete path was credited.

## Interpretation and falsification

The testable contribution is a paired discrepancy endpoint and a reproducible transfer challenge. Hash inventories and dependency tracking are established engineering techniques. Identical target results from conventional joins argue against attributing the benefit to a unique graph algorithm. Target-only scoring can miss invalid rationales. Future evaluations should measure admissibility of the evidence actually cited.

The same project authored the hypotheses, generator and scoring. The expected changes are consequences of the selected contracts. The 144 variants do not supply independent clinical observations, sampling intervals or prevalence estimates. Equal keys, trusted context, digest pinning, complete revision lineage and atomic cutoffs are assumed. The guard cannot authenticate a server, detect an omitted upstream event, infer a hidden lesion or correct source mislabeling. No clinical deployment, independent authorship or safety certification is claimed.

The language experiments remain separate. In the frozen 24 English–Korean pairs with 34 labels, expanded deterministic verification found 33, compared with 32 for the two-model gate. Neither arm added a false positive on that set. Later challenges exposed overblocking and conditional errors. These transfer experiments use structured events and supply no evidence that an LLM improves extraction or clinical outcomes.

## Next study

Independent English- and Korean-speaking authors should produce original fictional scenarios with competing diagnoses, incomplete cross-site histories and verified corrections. Compare conventional tables with the same inventory and evidence display against the graph. Measure wrong-path endorsement, unnecessary holds and review time using blinded adjudication. Register tolerances and stopping rules before any participant sessions. A positive simulation would still leave real-world benefit unresolved.

## Sources and disclosure

1. Lin KJ et al. Out-of-system care and recording of patient characteristics. Epidemiology. [PubMed 29283893](https://pubmed.ncbi.nlm.nih.gov/29283893/) · [DOI 10.1097/EDE.0000000000000794](https://doi.org/10.1097/EDE.0000000000000794).
2. Atlas SJ et al. Follow-up of overdue abnormal cancer screening test results. JAMA. [PubMed 37815566](https://pubmed.ncbi.nlm.nih.gov/37815566/) · [DOI 10.1001/jama.2023.18755](https://doi.org/10.1001/jama.2023.18755).

AI-assisted study design, implementation, analysis and drafting. Human verification, authorship accountability, competing interests, funding, data and code rights and institutional determinations remain pending. This document is an internal draft.
