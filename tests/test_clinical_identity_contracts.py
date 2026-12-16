"""Source/evidence invariants specified before T05 production implementation."""
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone, timedelta
import pytest


def api():
    from src.clinloop_engine import clinical_identity as identity
    return identity


def patient():
    from src.clinloop_engine.source_identity import SourceIdentity
    return api().PatientIdentity(SourceIdentity('synthetic-KR','fhir',('https://hospital.invalid/r4','https://alias.invalid/r4')), '1001')


def test_same_source_approved_aliases_identify_same_document_without_using_url_as_namespace():
    m=api(); p=patient()
    a=m.DocumentIdentity(m.SourceReference(p,'https://hospital.invalid/r4/DiagnosticReport/report-1'))
    b=m.DocumentIdentity(m.SourceReference(p,'https://alias.invalid/r4/DiagnosticReport/report-1'))
    c=m.DocumentIdentity(m.SourceReference(p,'DiagnosticReport/report-1'))
    assert a.id==b.id==c.id
    with pytest.raises(ValueError): m.SourceReference(p,'https://foreign.invalid/r4/DiagnosticReport/report-1')


def test_revision_and_exact_unicode_evidence_do_not_normalize_away_source_positions():
    m=api();d=m.DocumentIdentity(m.SourceReference(patient(),'DiagnosticReport/r'))
    text='좌측 종괴. Biopsy advised. 좌측 종괴.'
    r=m.DocumentRevision(d,'v1',text)
    a=m.EvidenceSpan(r,0,5,text[:5]);start=text.rindex('좌측');b=m.EvidenceSpan(r,start,len(text),text[start:])
    assert a.id!=b.id and a.quote==text[:5]
    with pytest.raises(ValueError):m.EvidenceSpan(r,0,5,'wrong')
    with pytest.raises(ValueError):m.EvidenceSpan(r,True,5,text[:5])
    with pytest.raises(FrozenInstanceError):r.original_text='changed'


def test_document_revision_cannot_silently_swallow_a_versioned_reference():
    m=api();p=patient();ref=m.SourceReference(p,'DiagnosticReport/r/_history/v2')
    assert ref.version=='v2'
    with pytest.raises(ValueError):m.DocumentIdentity(ref)


@pytest.mark.parametrize('ref',['foreign/path/Patient/1001','ftp://foreign.invalid/Patient/1001','Patient/2002','Patient/1001?source=other'])
def test_untrusted_or_conflicting_reference_is_not_a_local_patient(ref):
    with pytest.raises(ValueError): api().SourceReference(patient(),ref)


def test_namespace_is_not_constructed_from_serialized_payload_or_demographics():
    m=api()
    with pytest.raises(ValueError):m.PatientIdentity('untrusted-namespace','1001')
    with pytest.raises(ValueError):m.PatientIdentity(patient().source,'patient with spaces')


def test_typed_clinical_values_reject_hidden_contradictions_and_cross_patient_evidence():
    m=api();p=patient();r=m.DocumentRevision(m.DocumentIdentity(m.SourceReference(p,'DiagnosticReport/r')),'1','12 mm mass')
    evidence=m.EvidenceSpan(r,0,5,'12 mm')
    with pytest.raises(ValueError):m.Cardinality(exact=True)
    with pytest.raises(ValueError):m.Anatomy('breast','left',('left','right'))
    with pytest.raises(ValueError):m.Measurement('1e999999999','mm',evidence)
    with pytest.raises(ValueError):m.ReferenceLink(p,'target','source_asserted',(m.SourceReference(p,'Specimen/s'),),evidence)
    assert m.Measurement('0.00000000000000000000000000000100','mm',evidence).value=='0.000000000000000000000000000001'


def test_explicit_unknown_reference_link_requires_reason_not_a_fabricated_resource():
    m=api();p=patient()
    link=m.ReferenceLink(p,'target','unresolved',reason='No target ID in original')
    assert link.references==() and not link.authorizes_closure
    with pytest.raises(ValueError):m.ReferenceLink(p,'target','unresolved')


def test_hash_collision_cannot_make_different_patients_pass_context_validation(monkeypatch):
    m=api();p=patient();q=m.PatientIdentity(p.source,'1002')
    r=m.DocumentRevision(m.DocumentIdentity(m.SourceReference(q,'DiagnosticReport/r')),'1','Target A')
    evidence=m.EvidenceSpan(r,0,8,'Target A')
    monkeypatch.setattr(m,'_digest',lambda *_:'a'*64)
    with pytest.raises(ValueError):m.ReferenceLink(p,'target','source_asserted',(m.SourceReference(p,'BodyStructure/a'),),evidence)


def test_contract_registry_and_serialized_packet_never_mix_configured_namespaces():
    from src.clinloop_engine.obligation_instances import ContractRegistry,dumps
    from src.clinloop_engine.source_identity import SourceIdentity
    m=api();p=patient();q=m.PatientIdentity(SourceIdentity('other-hospital','fhir'),'1001')
    registry=ContractRegistry();registry.add(p);before=registry.records
    with pytest.raises(ValueError):registry.add(q)
    assert registry.records==before
    with pytest.raises(ValueError):dumps((p,q))


def test_registry_cannot_collect_same_logical_document_under_conflicting_patient_owners():
    from src.clinloop_engine.obligation_instances import ContractRegistry,dumps
    m=api();p=patient();q=m.PatientIdentity(p.source,'1002')
    a=m.DocumentRevision(m.DocumentIdentity(m.SourceReference(p,'DiagnosticReport/same')),'1','Synthetic report')
    b=m.DocumentRevision(m.DocumentIdentity(m.SourceReference(q,'DiagnosticReport/same')),'2','Synthetic report amended')
    registry=ContractRegistry();registry.add(a);before=registry.records
    with pytest.raises(ValueError):registry.add(b)
    assert registry.records==before
    with pytest.raises(ValueError):dumps((a,b))


@pytest.mark.parametrize('kind',['BodyStructure','Specimen','Encounter','Procedure'])
def test_patient_owned_reference_cannot_change_owner_in_another_version(kind):
    from src.clinloop_engine.obligation_instances import ContractRegistry
    m=api();p=patient();q=m.PatientIdentity(p.source,'1002')
    registry=ContractRegistry();registry.add(m.SourceReference(p,kind+'/same/_history/1'));before=registry.records
    with pytest.raises(ValueError):registry.add(m.SourceReference(q,kind+'/same/_history/2'))
    assert registry.records==before


def test_different_patients_with_distinct_documents_remain_independent_in_one_source():
    from src.clinloop_engine.obligation_instances import ContractRegistry,dumps,loads
    m=api();p=patient();q=m.PatientIdentity(p.source,'1002')
    a=m.DocumentRevision(m.DocumentIdentity(m.SourceReference(p,'DiagnosticReport/a')),'1','Synthetic report')
    b=m.DocumentRevision(m.DocumentIdentity(m.SourceReference(q,'DiagnosticReport/b')),'1','Synthetic report')
    registry=ContractRegistry();registry.add(a);registry.add(b)
    assert {a.id,b.id} <= {r.id for r in registry.records}
    assert len(loads(dumps((a,b)),p.source))==2
