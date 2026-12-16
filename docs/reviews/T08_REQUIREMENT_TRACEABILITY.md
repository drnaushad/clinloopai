# T08 requirement traceability

Frozen preimplementation reference SHA256 `6e6fc923607f8a7c8db286f6166a4a864df4aa74ee1406f7f9010d71ecc6a91e`. ADR and graph contract map all rows to isolated research source; full exact test methods/lines, receipts, unresolved risks and review status are in the external `requirement-test-traceability.json`. A family can use multiple test levels; 30 families are not 30 independent patients or a clinical accuracy denominator.

| Case | Family | Tests |
|---|---|---|
| t08-01 | two_same_rule | `test_t08_independent_two_same_rule_findings_survive` |
| t08-02 | separate_sources | `test_t08_independent_source_isolation` |
| t08-03 | multiple_actions | `test_t08_independent_multiple_actions_one_finding` |
| t08-04 | known_group | `test_t08_independent_e2e_coverage` |
| t08-05 | unknown_group | `test_t08_independent_unknown_group_retains_cardinality` |
| t08-06 | generic_biopsy | `test_unavailable_profile_never_manufactures_annotations` |
| t08-07 | partial | `test_real_pipeline_keeps_group_and_missing_target` |
| t08-08 | one_procedure_multi_target | `test_t08_independent_e2e_coverage` |
| t08-09 | duplicate_same_target | `test_t08_independent_e2e_coverage` |
| t08-10 | same_ids_different_institutions | `test_source_and_patient_identity_do_not_alias` |
| t08-11 | different_patients | `test_t08_independent_unrelated_patient_ignored`, `test_t08_independent_same_institution_two_patient_snapshots` |
| t08-12 | different_episodes | `test_t08_independent_e2e_coverage` |
| t08-13 | same_side_wrong_target | `test_t08_independent_e2e_coverage` |
| t08-14 | wrong_milestone | `test_consistently_corrupt_research_rows_rejected`, `test_t08_independent_final_result_not_sampling` |
| t08-15 | unavailable_unsupported | `test_t08_independent_no_candidates_is_unsupported` |
| t08-16 | contradictory_relationships | `test_t08_independent_e2e_coverage` |
| t08-17 | amendment | `test_correction_does_not_inherit_supported_graph` |
| t08-18 | late_arrival | `test_t08_independent_late_evidence_new_snapshot`, `test_t08_independent_explicit_deadline_c10_boundary` |
| t08-19 | duplicate_import | `test_t08_independent_replay_permutation` |
| t08-20 | shuffled_resources | `test_resource_permutations_replay_and_partition`, `test_t08_independent_timezone_invariance` |
| t08-21 | repeated_wording | `test_t08_independent_identical_wording_distinct_spans` |
| t08-22 | korean_english | `test_t08_independent_language_preserved` |
| t08-23 | serialization | `test_t08_independent_json_roundtrip_and_mutation_isolation` |
| t08-24 | invalid_relationships | `test_adversarial_missing_milestone_relationship_rejected`, `test_adversarial_dangling_typed_record_reference_rejected`, `test_adversarial_missing_required_membership_not_accepted`, `test_adversarial_embedded_patient_identity_mismatch_rejected`, `test_adversarial_decision_graph_loss_rejected`, `test_adversarial_slice_source_assertions_cannot_silently_disappear`, `test_adversarial_slice_action_edge_loss_rejected`, `test_adversarial_slice_action_payload_must_match_extraction`, `test_graph_and_output_invariants_reject_corruption` |
| t08-25 | failure_atomicity | `test_actual_invalid_snapshot_failure_preserves_previous` |
| t08-26 | stale_response | `test_t08_independent_stale_same_patient_response_rejected`, `test_t08_independent_patient_switch_rejects_stale_response`, `test_t08_independent_cross_session_ticket_rejected` |
| t08-27 | detector_graph_agreement | `test_t08_independent_projection_consistency_no_closure` |
| t08-28 | deadlines_witnesses | `test_t08_independent_explicit_deadline_c10_boundary`, `test_t08_independent_all_supplied_source_witnesses_preserved` |
| t08-29 | no_clinical_closure | `test_consistently_corrupt_research_rows_rejected`, `test_t08_independent_projection_consistency_no_closure` |
| t08-30 | legacy_unchanged | `tests/test_r018_containment.py`, `tests/test_closure_scope.py`, `tests/test_patient_graph_state.py`, `tests/test_clinloop.py` |

C10: explicit typed deadline/private projector boundary plus actual T07 matcher; no invented T06 date extraction. I04: permutation, duplicate replay, equivalent timezone semantics and canonical round trip. Family30 is unchanged active-source regression/full historical benchmark, not active migration. All human clinical/source-profile approvals remain pending.
