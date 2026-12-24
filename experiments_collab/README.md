# Specialist collaboration experiment

Research-only, fixed synthetic cases. Baseline 255f8e02fa022913fcdeb9835cb5a8ea7b9348b4. Frozen input commit c97c18c. No routes, storage writes to the application, workflow transitions or clinical authority. Model output never becomes a FHIR event.

## Findings

32 new reports, 16 paired EN/KO scenarios, 34 positive category and line references. Authored engineering labels without clinician review. All 15 pinned models ran locally in sequence. 479 of 480 responses available, including 129 incomplete reviews. MedLlama 2 returned nonexistent lines 2 and 3 on the one-line instruction-injection case en-14. The reader refused the output. Failed cases stay in the denominator. Total 13,047 reported generation tokens and 1,259.85 seconds summed adapter and verification time including loading. No speedup demonstrated.

|Verified source mention arm|TP|FP|FN|F1|
|---|---:|---:|---:|---:|
|Deterministic catalogue|34|0|0|1.000|
|Language default with specialist prompt|34|0|0|1.000|
|Specialist consensus|34|0|0|1.000|
|Unique source links on rule edges|9|0|25|0.419|
|Rule links plus consensus|34|0|0|1.000|

The catalogue ablation submits every deterministic eligible pair to the existing verifier without any inference. All other arms share its gates. The hybrid is bounded by that candidate set by design. It cannot recover a missing candidate. No additional TP over the catalogue or language lead. The 25 extra mentions versus uniquely linked edges are review suggestions, not recovered obligations. Graph links and text extraction answer different questions. The degenerate paired bootstrap difference against the lead reflects identical results here, not evidence of equivalence. Do not extrapolate or use these data for tuning.

## Architecture and safety limits

The full panel runs in shadow, one full text prompt each. The lead is EXAONE 4.5 for Korean and MedGemma 27B for English. Five medical readers, two bilingual readers, four structural readers, two reasoning readers and two Llama controls. Every model uses the v9.1 verifier. At least one medical and one complementary specialist must agree on the same category and source line. Controls do not vote. Joint verification rechecks conflicts and repeated targets. No majority can override a verified graph anchor. Model failures, unselected passages and disagreements remain inspectable. Check checksums before replay. Hashes detect changes but are not authentication.

Each patient has a separate synthetic FHIR DiagnosticReport. The actual DynamicTemporalHypergraph and ClinLoopDetector run at 24 hours with rule deadlines. A narrow rule map plus unique, same-report source support is required. Original graph edges are retained in traces.json. The review export also requires the entire quoted line. 18/27 edges remained review-only including nine on negative cases (both languages for history, corrections, uncertainty and embedded instructions plus Korean conditional advice). These are unresolved risks in the underlying rule pipeline. The projection contains them without changing legacy behavior. Never use raw rule edges as validated alerts. No automatic closure, inferred target identity, patient-level treatment endpoint or prospective evaluation. One report per patient does not test longitudinal clinical outcomes. Graph regression tests also cover amendments and partial sampling.

## Reproduction

From the checkout root with existing dependencies run

    (cd experiments_collab && sha256sum -c SHA256SUMS)
    python -B -m experiments_collab.score
    python -B -m experiments_collab.review
    (cd experiments_collab && sha256sum -c replay.sha256)
    python -B -m pytest -q -p no:cacheprovider experiments_collab tests/test_t08_graph.py tests/test_graph*py tests/test_catalogue*.py tests/test_t12_instance_accuracy_acceptance.py

For new inference use a separate empty output checkout of the frozen input commit with identical installed model digests. Run PYTHONPATH=. python -B experiments_collab/infer.py there. The runner refuses overwrite. Bring the analysis code into that checkout for scoring without replacing its outputs. Check model-level and language breakdowns in metrics.json, error ledger in ledger.json, actual responses in outputs.jsonl, rule deadlines and witness votes in traces.json and the derived review in review.json. The protocol and roles were fixed before inference. Analysis implementation was completed during the run and the extra review export was added after inspection.
