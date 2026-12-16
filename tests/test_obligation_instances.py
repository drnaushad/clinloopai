"""Independent synthetic T05 contracts, specified before implementation.

These tests do not exercise target extraction or authorize clinical closure.
Identity comparisons assert clinical distinctions, never a copied hash formula.
"""
from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone
import json

import pytest

from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine import clinical_identity as ci
from src.clinloop_engine.clinical_identity import (
    PatientIdentity, SourceReference, DocumentIdentity, DocumentRevision,
    EvidenceSpan, Anatomy, Measurement, Cardinality, ReferenceLink,
)
from src.clinloop_engine.obligation_instances import (
    FindingMention, TargetGroup, CoverageRequirement, Deadline,
    ObligationInstance, CompletionEvidence, LegacyObligation, IdentityRelation,
    ContractRegistry, dumps, loads,
)


A = SourceIdentity('synthetic-a', 'ehr', (
    'https://a.synthetic.invalid/fhir', 'https://alias-a.synthetic.invalid/r4'))
B = SourceIdentity('synthetic-b', 'ehr', ('https://b.synthetic.invalid/fhir',))
TEXT = '좌측 유방 종괴 A 12 mm. biopsy advised. 좌측 유방 종괴 B 9 mm. biopsy advised.'


def patient(local_id='1001', source=A):
    return PatientIdentity(source, local_id)


def revision(version='1', text=TEXT, owner=None, reference='DiagnosticReport/report-1'):
    return DocumentRevision(DocumentIdentity(SourceReference(owner or patient(), reference)),
                            version, text, text_status='complete')


def span(rev=None, occurrence=0, quote='biopsy advised.'):
    rev = rev or revision()
    start = rev.original_text.index(quote)
    for _ in range(occurrence):
        start = rev.original_text.index(quote, start + len(quote))
    return EvidenceSpan(rev, start, start + len(quote), quote)


def mention(rev=None, occurrence=0, **kwargs):
    evidence = kwargs.pop('evidence', None)
    values = dict(evidence=evidence if evidence is not None else span(rev, occurrence), anatomy=Anatomy('breast', 'left'),
                  cardinality=Cardinality(exact=1), assertion='present')
    values.update(kwargs)
    return FindingMention(**values)


def obligation(finding=None, **kwargs):
    finding = finding or mention()
    values = dict(coverage=CoverageRequirement(finding, 'all_explicit'),
                  rule_id='R018', rule_version='synthetic.v1', action='biopsy',
                  milestone='pathology_result', recommendation=finding.evidence,
                  episode=ReferenceLink(finding.patient, 'episode', 'unresolved',
                                        reason='Source does not name an episode'),
                  deadline=Deadline(datetime(2027, 1, 1, tzinfo=timezone.utc),
                                    'source_recommendation', finding.evidence))
    values.update(kwargs)
    return ObligationInstance(**values)


def mutate_json(value, predicate, transform):
    if isinstance(value, dict):
        changed = {k: mutate_json(v, predicate, transform) for k, v in value.items()}
        return transform(changed) if predicate(changed) else changed
    if isinstance(value, list):
        return [mutate_json(v, predicate, transform) for v in value]
    return value


def test_two_left_breast_masses_sharing_r018_retain_individual_deadlines_and_regions():
    first = mention(occurrence=0)
    second = mention(occurrence=1, anatomy=Anatomy('breast upper outer quadrant', 'left'))
    later = Deadline(datetime(2027, 2, 1, tzinfo=timezone.utc),
                     'source_recommendation', second.evidence)
    obligations = (obligation(first), obligation(second, deadline=later))
    registry = ContractRegistry()
    for item in obligations:
        registry.add(item)
    assert first.id != second.id
    assert obligations[0].id != obligations[1].id
    assert {x.id for x in obligations} <= {x.id for x in registry.records}
    assert obligations[0].deadline.due_at != obligations[1].deadline.due_at
    assert first.anatomy != second.anatomy
    assert all(x.rule_id == 'R018' and x.authorizes_closure is False for x in obligations)


def test_two_lung_nodules_have_distinct_followup_instances():
    rev = revision(text='Left lung nodule. CT in 6 months. Right lung nodule. CT in 6 months.')
    left = mention(rev, 0, evidence=span(rev, 0, 'CT in 6 months.'), anatomy=Anatomy('lung', 'left'))
    right = mention(rev, 0, evidence=span(rev, 1, 'CT in 6 months.'), anatomy=Anatomy('lung', 'right'))
    first = obligation(left, rule_id='R005', action='CT', milestone='imaging_report')
    second = obligation(right, rule_id='R005', action='CT', milestone='imaging_report')
    assert first.id != second.id


@pytest.mark.parametrize('change', [dict(action='specialist_review'), dict(milestone='procedure_performed'),
                                  dict(rule_version='synthetic.v2'), dict(rule_id='R019')])
def test_one_finding_can_have_distinct_action_rule_and_milestone_obligations(change):
    original = obligation()
    other = obligation(original.coverage.scope, **change)
    assert original.id != other.id
    assert original.coverage.scope.id == other.coverage.scope.id


def test_repeated_identical_text_at_separate_source_spans_is_not_deduplicated():
    first, second = mention(occurrence=0), mention(occurrence=1)
    assert first.evidence.quote == second.evidence.quote
    assert first.evidence.start != second.evidence.start
    assert first.evidence.id != second.evidence.id
    assert first.id != second.id


def test_missing_target_and_episode_stay_unresolved_without_manufactured_lesions():
    item = obligation()
    assert item.coverage.scope.links == ()
    assert item.episode.status == 'unresolved'
    assert item.episode.references == ()
    assert not hasattr(item.coverage.scope, 'lesion_id')
    assert item.authorizes_closure is False


@pytest.mark.parametrize('cardinality', [Cardinality(), Cardinality(minimum=2)])
def test_unknown_plural_group_does_not_create_individual_targets(cardinality):
    group = TargetGroup(span(), cardinality)
    coverage = CoverageRequirement(group, 'unresolved_group')
    assert group.members == ()
    assert coverage.required_mentions == ()
    assert group.assignment == 'unresolved'
    with pytest.raises(ValueError):
        CoverageRequirement(group, 'all_explicit')


def test_explicit_group_can_require_both_known_mentions_without_authorizing_closure():
    first, second = mention(occurrence=0), mention(occurrence=1)
    group = TargetGroup(span(), Cardinality(exact=2), (second, first), 'explicit')
    coverage = CoverageRequirement(group, 'all_explicit')
    assert {x.id for x in coverage.required_mentions} == {first.id, second.id}
    assert obligation(first, coverage=coverage).authorizes_closure is False


def test_unresolved_group_can_retain_partial_members_without_exhaustive_coverage():
    group = TargetGroup(span(), Cardinality(exact=2), (mention(),), 'unresolved')
    assert len(group.members) == 1
    assert CoverageRequirement(group, 'unresolved_group').required_mentions == ()
    with pytest.raises(ValueError):
        CoverageRequirement(group, 'all_explicit')


@pytest.mark.parametrize('assignment', ['explicit', 'unresolved'])
def test_group_members_cannot_exceed_known_count_even_when_assignment_unresolved(assignment):
    with pytest.raises(ValueError):
        TargetGroup(span(), Cardinality(exact=1), (mention(), mention(occurrence=1)), assignment)


@pytest.mark.parametrize('bad_member', ['other_patient', 'other_source', 'other_revision', 'plural'])
@pytest.mark.parametrize('assignment', ['explicit', 'unresolved'])
def test_groups_reject_foreign_or_nonsingle_members_for_all_assignments(bad_member, assignment):
    if bad_member == 'other_patient':
        other = mention(revision(owner=patient('1002')))
    elif bad_member == 'other_source':
        other = mention(revision(owner=patient(source=B)))
    elif bad_member == 'other_revision':
        other = mention(revision(version='2'))
    else:
        other = mention(cardinality=Cardinality(minimum=2))
    with pytest.raises(ValueError):
        TargetGroup(span(), Cardinality(exact=1), (other,), assignment)


@pytest.mark.parametrize('bad', [dict(exact=True), dict(exact=0), dict(exact=-1),
                                dict(exact=1.0), dict(minimum=False),
                                dict(exact=2, minimum=1)])
def test_cardinality_rejects_bool_noninteger_nonpositive_and_contradictory_counts(bad):
    with pytest.raises(ValueError):
        Cardinality(**bad)


def test_same_local_finding_ids_cannot_merge_patients_or_sources():
    normal = mention()
    other_patient = mention(revision(owner=patient('1002')))
    other_source = mention(revision(owner=patient(source=B)))
    assert len({normal.id, other_patient.id, other_source.id}) == 3
    assert len({obligation(x).id for x in (normal, other_patient, other_source)}) == 3


def test_approved_reference_aliases_and_resource_order_preserve_replay_identity():
    normal = mention()
    alias = mention(revision(reference=A.endpoints[1] + '/DiagnosticReport/report-1'))
    relative = SourceReference(patient(), 'Procedure/biopsy-1/_history/3')
    absolute = SourceReference(patient(), A.endpoints[0] + '/Procedure/biopsy-1/_history/3')
    assert normal.id == alias.id
    assert obligation(normal).id == obligation(alias).id
    assert relative.id == absolute.id
    assert relative.logical_reference == 'Procedure/biopsy-1'
    assert relative.version == '3'
    assert dumps((obligation(normal), normal)) == dumps((normal, obligation(normal)))


@pytest.mark.parametrize('reference', [B.endpoints[0] + '/DiagnosticReport/report-1',
                                     A.endpoints[0] + '-evil/DiagnosticReport/report-1',
                                     'Patient/1002'])
def test_reference_cannot_override_trusted_source_or_conflict_with_patient(reference):
    with pytest.raises(ValueError):
        SourceReference(patient(), reference)


def test_new_report_revision_does_not_inherit_mention_or_obligation_identity():
    old = mention(revision('1'))
    amended = mention(revision('2'))
    assert old.evidence.revision.document.id == amended.evidence.revision.document.id
    assert old.evidence.revision.id != amended.evidence.revision.id
    assert old.id != amended.id
    assert obligation(old).id != obligation(amended).id
    relation = IdentityRelation(old, amended, 'supersedes', 'source_asserted',
                                amended.evidence, 'Source explicitly amends prior report')
    registry = ContractRegistry()
    registry.add(relation)
    assert {old.id, amended.id} <= {x.id for x in registry.records}
    assert obligation(amended).authorizes_closure is False


def test_missing_version_does_not_invent_one_and_changed_content_changes_revision():
    first = revision(None)
    second = revision(None, TEXT + ' Amendment.')
    assert first.version is None and second.version is None
    assert first.id != second.id


def test_same_document_version_with_changed_original_text_is_atomic_registry_conflict():
    registry = ContractRegistry()
    registry.add(obligation())
    before = registry.records
    changed = mention(revision('1', TEXT + ' additional source sentence.'))
    with pytest.raises(ValueError):
        registry.add(obligation(changed))
    assert registry.records == before


def test_same_mention_identity_with_changed_clinical_facts_is_conflicting_replay():
    original = mention()
    changed = replace(original, anatomy=Anatomy('breast', 'right'))
    assert original.id == changed.id
    registry = ContractRegistry()
    registry.add(original)
    before = registry.records
    with pytest.raises(ValueError):
        registry.add(changed)
    assert registry.records == before


def test_same_obligation_identity_with_changed_deadline_is_conflicting_replay():
    original = obligation()
    changed = replace(original, deadline=replace(original.deadline,
                      due_at=original.deadline.due_at + timedelta(days=1)))
    assert original.id == changed.id
    registry = ContractRegistry()
    registry.add(original)
    before = registry.records
    with pytest.raises(ValueError):
        registry.add(changed)
    assert registry.records == before


def test_interpretation_version_change_requires_a_new_mention_identity():
    original = mention()
    revised = replace(original, interpretation_version='manual.v2')
    assert original.id != revised.id


def test_exact_unicode_evidence_is_separate_from_normalized_text_and_roundtrips():
    rev = revision(text='한국어 English e\u0301 é 😀  질량\nbiopsy advised.')
    item = mention(rev, derived_text='Korean English normalized summary')
    decoded = loads(dumps((item,)), A)
    assert decoded == (item,)
    assert decoded[0].evidence.revision.original_text == rev.original_text
    assert decoded[0].derived_text != decoded[0].evidence.revision.original_text
    assert revision(text='e\u0301').id != revision(text='é').id


@pytest.mark.parametrize('bad_span', [(-1, 2, 'xx'), (0, 0, ''), (0, 9999, 'xx'),
                                     (0, 2, 'wrong'), (True, 2, 'xx')])
def test_span_must_exactly_anchor_nonempty_original_unicode_text(bad_span):
    with pytest.raises(ValueError):
        EvidenceSpan(revision(), *bad_span)


def test_conflicting_anatomy_and_assertion_remain_explicit():
    anatomy = Anatomy(None, 'conflicting', ('left breast', 'right breast'))
    item = mention(anatomy=anatomy, assertion='conflicting',
                   uncertainty=('Report body and impression disagree',))
    assert item.anatomy.conflicts == anatomy.conflicts
    assert loads(dumps((item,)), A) == (item,)


@pytest.mark.parametrize('factory', [lambda: Anatomy('breast', 'conflicting'),
                                   lambda: Anatomy('breast', 'left', ('left', 'right')),
                                   lambda: mention(assertion='uncertain'),
                                   lambda: mention(assertion='conflicting')])
def test_conflicts_and_uncertain_assertions_require_explicit_reasons(factory):
    with pytest.raises(ValueError):
        factory()


def test_measurements_preserve_source_quote_without_inferred_unit_conversion():
    evidence = span(revision(), quote='12 mm')
    measurement = Measurement('12.00', 'mm', evidence)
    item = mention(measurements=(measurement,))
    assert measurement.value == '12'
    assert measurement.unit == 'mm'
    assert item.measurements[0].evidence.quote == '12 mm'


@pytest.mark.parametrize('value', ['NaN', 'Infinity', '-Infinity', '', 'twelve'])
def test_nonfinite_or_nondecimal_measurement_is_refused(value):
    with pytest.raises(ValueError):
        Measurement(value, 'mm', span(quote='12 mm'))


def test_equivalent_timezone_instants_are_replay_equivalent():
    original = obligation()
    korea = timezone(timedelta(hours=9))
    same = replace(original, deadline=replace(original.deadline,
                   due_at=original.deadline.due_at.astimezone(korea)))
    assert original.id == same.id
    assert dumps((original,)) == dumps((same,))
    registry = ContractRegistry()
    registry.add(original)
    assert registry.add(same) == original


@pytest.mark.parametrize('factory', [
    lambda: Deadline(datetime(2027, 1, 1), 'source_recommendation', span()),
    lambda: Deadline(datetime(2027, 1, 1, tzinfo=timezone.utc), 'source_recommendation', None),
    lambda: Deadline(datetime(2027, 1, 1, tzinfo=timezone.utc), 'rule_policy', span()),
    lambda: Deadline(datetime(2027, 1, 1, tzinfo=timezone.utc), 'unresolved', span(), reason='unknown'),
    lambda: Deadline(None, 'unresolved', None),
])
def test_deadlines_refuse_naive_unproven_or_contradictory_states(factory):
    with pytest.raises(ValueError):
        factory()


@pytest.mark.parametrize('field', ['recommendation', 'episode', 'deadline'])
@pytest.mark.parametrize('foreign', ['patient', 'source', 'revision'])
def test_obligation_rejects_mixed_context_for_all_nested_evidence(field, foreign):
    owner = patient('1002') if foreign == 'patient' else patient(source=B) if foreign == 'source' else patient()
    wrong_span = span(revision('2' if foreign == 'revision' else '1', owner=owner))
    if field == 'recommendation':
        value = wrong_span
    elif field == 'deadline':
        value = Deadline(datetime(2027, 1, 1, tzinfo=timezone.utc), 'source_recommendation', wrong_span)
    else:
        value = ReferenceLink(owner, 'episode', 'source_asserted',
                              (SourceReference(owner, 'Encounter/episode-1'),), wrong_span)
    with pytest.raises(ValueError):
        obligation(**{field: value})


def test_completion_can_assert_multiple_targets_without_closing_anything():
    first, second = mention(), mention(occurrence=1)
    later = span(revision('2', 'Procedure covered both named masses.'), quote='Procedure covered both named masses.')
    completion = CompletionEvidence(SourceReference(patient(), 'Procedure/biopsy-1/_history/3'),
                                    later, 'pathology_result', (first, second))
    assert {m.id for m in completion.asserted_targets} == {first.id, second.id}
    assert completion.reference.version == '3'
    assert completion.authorizes_closure is False
    assert loads(dumps((completion,)), A) == (completion,)
    assert obligation(first).authorizes_closure is False


def test_legacy_closed_record_remains_coarse_unresolved_compatibility_data():
    legacy = LegacyObligation(patient(), '1001:R018:left', 'R018', 'closed',
                              SourceReference(patient(), 'DiagnosticReport/report-1'))
    assert legacy.resolution == 'unresolved_legacy_scope'
    assert legacy.historical_status == 'closed'
    assert not hasattr(legacy, 'lesion_id')
    assert not hasattr(legacy, 'coverage')
    assert loads(dumps((legacy,)), A) == (legacy,)


@pytest.mark.parametrize('resource', ['Patient/1001', 'DiagnosticReport/report-1', 'Specimen/s-1', 'Encounter/e-1'])
def test_biological_equivalence_cannot_label_nonlesion_resource_types(resource):
    left = SourceReference(patient(), resource)
    right = SourceReference(patient(), 'BodyStructure/lesion-1')
    with pytest.raises(ValueError):
        IdentityRelation(left, right, 'biological_equivalence_assertion',
                         'source_asserted', span(), 'Explicit synthetic assertion')


def test_biological_assertion_is_representable_without_merging_mentions():
    old, new = mention(), mention(revision('2'))
    relation = IdentityRelation(old, new, 'biological_equivalence_assertion',
                                'unresolved', new.evidence, 'Equivalence cannot be established')
    assert relation.left.id != relation.right.id
    assert loads(dumps((relation,)), A) == (relation,)


def test_explicit_bodystructure_equivalence_remains_assertion_without_identity_merge():
    left = SourceReference(patient(), 'BodyStructure/lesion-old')
    right = SourceReference(patient(), 'BodyStructure/lesion-new')
    relation = IdentityRelation(left, right, 'biological_equivalence_assertion',
                                'source_asserted', span(), 'Source names the relationship')
    assert left.id != right.id
    assert loads(dumps((relation,)), A) == (relation,)


@pytest.mark.parametrize('kind,reference', [('target', 'Specimen/s-1'),
                                          ('specimen', 'BodyStructure/lesion-1'),
                                          ('episode', 'Procedure/p-1')])
def test_reference_link_type_must_match_declared_clinical_relationship(kind, reference):
    with pytest.raises(ValueError):
        ReferenceLink(patient(), kind, 'source_asserted',
                      (SourceReference(patient(), reference),), span())


@pytest.mark.parametrize('status,references,evidence,reason', [
    ('source_asserted', (), True, ''),
    ('source_asserted', ('BodyStructure/a', 'BodyStructure/b'), True, ''),
    ('source_asserted', ('BodyStructure/a',), False, ''),
    ('conflicting', ('BodyStructure/a',), True, ''),
    ('unresolved', (), False, ''),
])
def test_reference_link_refuses_unsupported_assertion_and_unexplained_uncertainty(status, references, evidence, reason):
    with pytest.raises(ValueError):
        ReferenceLink(patient(), 'target', status,
                      tuple(SourceReference(patient(), ref) for ref in references),
                      span() if evidence else None, reason)


def test_duplicate_explicit_group_members_cannot_satisfy_target_count():
    first = mention()
    with pytest.raises(ValueError):
        TargetGroup(span(), Cardinality(exact=2), (first, first), 'explicit')


def test_explicit_group_cannot_claim_unknown_or_incomplete_membership():
    for cardinality in (Cardinality(), Cardinality(minimum=2), Cardinality(exact=2)):
        with pytest.raises(ValueError):
            TargetGroup(span(), cardinality, (mention(),), 'explicit')


def test_completion_cannot_assign_other_patient_target_or_evidence():
    foreign = mention(revision(owner=patient('1002')))
    with pytest.raises(ValueError):
        CompletionEvidence(SourceReference(patient(), 'Procedure/biopsy-1'),
                           span(), 'pathology_result', (foreign,))
    with pytest.raises(ValueError):
        CompletionEvidence(SourceReference(patient(), 'Procedure/biopsy-1'),
                           foreign.evidence, 'pathology_result', (mention(),))


def test_duplicate_replay_and_top_level_order_have_canonical_serialization():
    first, second = obligation(), obligation(mention(occurrence=1))
    assert dumps((first, second, first)) == dumps((second, first))
    restored = loads(dumps((second, first)), A)
    assert {x.id for x in restored} == {first.id, second.id}
    assert dumps(restored) == dumps((first, second))


def test_payload_cannot_configure_a_different_trusted_source():
    with pytest.raises(ValueError):
        loads(dumps((obligation(),)), B)


def test_serialized_ids_are_recomputed_and_checked():
    item = obligation()
    payload = dumps((item,))
    tampered = payload.replace(json.dumps(item.id), json.dumps('forged-contract-id'))
    assert tampered != payload
    with pytest.raises(ValueError):
        loads(tampered, A)


@pytest.mark.parametrize('field,value', [('authorizes_closure', True), ('loop_status', 'closed'),
                                        ('completed_at', '2027-01-01T00:00:00Z')])
def test_codec_rejects_added_clinical_completion_fields(field, value):
    parsed = json.loads(dumps((obligation(),)))
    changed = mutate_json(parsed, lambda obj: obj.get('rule_id') == 'R018',
                          lambda obj: {**obj, field: value})
    assert changed != parsed
    with pytest.raises(ValueError):
        loads(json.dumps(changed, ensure_ascii=False), A)


def test_codec_rejects_unknown_envelope_fields_and_duplicate_json_keys():
    original = json.loads(dumps((obligation(),)))
    assert isinstance(original, dict)
    with pytest.raises(ValueError):
        loads(json.dumps({**original, 'unrecognized_contract_field': 1}), A)
    key, value = next(iter(original.items()))
    duplicate = '{' + json.dumps(key) + ':' + json.dumps(value) + ',' + dumps((obligation(),))[1:]
    with pytest.raises(ValueError):
        loads(duplicate, A)


@pytest.mark.parametrize('payload', ['NaN', '{"x":Infinity}', '[' * 100 + '0' + ']' * 100,
                                    '"' + '한' * 200000 + '"'])
def test_codec_rejects_nonfinite_deep_or_oversize_payloads(payload):
    with pytest.raises(ValueError):
        loads(payload, A)


def test_registry_collision_refuses_distinct_identity_and_leaves_state_atomic(monkeypatch):
    monkeypatch.setattr(ci, '_digest', lambda *_args, **_kwargs: 'c' * 64)
    first, second = mention(), mention(occurrence=1)
    assert first.id == second.id
    registry = ContractRegistry()
    registry.add(first)
    before = registry.records
    with pytest.raises(ValueError):
        registry.add(second)
    assert registry.records == before


def test_records_are_immutable_and_registry_replay_does_not_mutate_them():
    item = obligation()
    with pytest.raises((FrozenInstanceError, AttributeError)):
        item.rule_id = 'R999'
    registry = ContractRegistry()
    registry.add(item)
    before = registry.records
    registry.add(item)
    assert registry.records == before
    assert isinstance(registry.records, tuple)


@pytest.mark.parametrize('assignment', ['explicit', 'unresolved'])
def test_reinterpreted_same_source_anchor_cannot_count_as_two_individual_targets(assignment):
    original = mention()
    reinterpreted = replace(original, interpretation_version='manual.v2')
    assert original.id != reinterpreted.id
    assert original.evidence.id == reinterpreted.evidence.id
    with pytest.raises(ValueError):
        TargetGroup(original.evidence, Cardinality(exact=2),
                    (original, reinterpreted), assignment)
