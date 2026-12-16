"""Synthetic T06 boundary tests, written before the FHIR adapter."""
from copy import deepcopy
import pytest
from src.clinloop_engine.source_identity import SourceIdentity

SOURCE=SourceIdentity('synthetic-t06','ehr',('https://hospital.invalid/r4','https://alias.invalid/r4'))

def bundle():
    rows=[
      {'resourceType':'Patient','id':'p'},
      {'resourceType':'DiagnosticReport','id':'r','subject':{'reference':'Patient/p'},'meta':{'versionId':'1'},'conclusion':'Left breast mass A 10 mm. Biopsy of mass A is recommended.','result':[{'reference':'Observation/o'}],'basedOn':[{'reference':'ServiceRequest/s'}],'specimen':[{'reference':'Specimen/a'}],'encounter':{'reference':'Encounter/e'}},
      {'resourceType':'Observation','id':'o','subject':{'reference':'Patient/p'},'focus':[{'reference':'BodyStructure/b'}],'valueString':'Left breast mass A 10 mm.'},
      {'resourceType':'BodyStructure','id':'b','patient':{'reference':'Patient/p'},'location':{'text':'Left breast'}},
      {'resourceType':'ServiceRequest','id':'s','subject':{'reference':'Patient/p'},'encounter':{'reference':'Encounter/e'}},
      {'resourceType':'Procedure','id':'x','subject':{'reference':'Patient/p'},'basedOn':[{'reference':'ServiceRequest/s'}],'report':[{'reference':'DiagnosticReport/r'}]},
      {'resourceType':'Specimen','id':'a','subject':{'reference':'Patient/p'},'request':[{'reference':'ServiceRequest/s'}]},
      {'resourceType':'Encounter','id':'e','subject':{'reference':'Patient/p'}},
      {'resourceType':'DocumentReference','id':'d','subject':{'reference':'Patient/p'},'description':'Left breast mass A 10 mm.','content':[{'attachment':{'url':'https://hospital.invalid/r4/Binary/missing'}}]},
    ]
    return {'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in rows]}

def extract(b=None):
    from src.clinloop_engine.breast_fhir import extract_fhir
    return extract_fhir(b or bundle(),SOURCE,'p')

def test_source_context_and_resource_order_are_stable_without_linking_same_labels_across_reports():
    b=bundle(); a=extract(b); b['entry'].reverse(); z=extract(b)
    assert a.to_dict()==z.to_dict()
    assert len(a.reports)==3
    assert not a.authorizes_closure and a.completeness=='not_established'
    assert all(not r.authorizes_closure for r in a.reports)
    ids=[f.mention.id for r in a.reports for f in r.findings]
    assert len(set(ids))==3
    assert all(not f.mention.links for r in a.reports for f in r.findings)
    assert {x.origin.resource_type for x in a.relationships} >= {'DiagnosticReport','Observation','ServiceRequest','Procedure','Specimen'}
    assert all(x.status=='source_asserted' for x in a.relationships)
    assert a.issues # attached binary not fetched; description not full report

def test_approved_absolute_references_normalize_without_url_as_patient_namespace():
    b=bundle(); b['entry'][1]['resource']['result'][0]['reference']='https://alias.invalid/r4/Observation/o'
    assert extract(b).to_dict()==extract().to_dict()

@pytest.mark.parametrize('field,reference',[('result','https://foreign.invalid/r4/Observation/o'),('result','Observation/foreign'),('specimen','Specimen/foreign'),('encounter','Encounter/foreign')])
def test_cross_source_or_cross_patient_relationship_never_transfers_facts(field,reference):
    b=bundle(); r=b['entry'][1]['resource']; r[field]=({'reference':reference} if field=='encounter' else [{'reference':reference}])
    if not reference.startswith('https:'):
        typ,id=reference.split('/');b['entry'].append({'resource':{'resourceType':typ,'id':id,'subject':{'reference':'Patient/other'}}})
    with pytest.raises(ValueError):extract(b)

def test_missing_referent_remains_unresolved_not_an_inherited_patient_or_coverage_claim():
    b=bundle();b['entry'][1]['resource']['result']=[{'reference':'Observation/absent'}]
    a=extract(b);x=next(x for x in a.relationships if x.target.reference=='Observation/absent')
    assert x.status=='unresolved' and x.reason
    assert not a.authorizes_closure

def test_unowned_or_duplicate_conflicting_resources_are_not_guessed_or_overwritten():
    b=bundle();del b['entry'][2]['resource']['subject']
    assert next(x for x in extract(b).relationships if x.target.reference=='Observation/o').status=='unresolved'
    b=bundle();other=deepcopy(b['entry'][2]);other['resource']['valueString']='Right breast mass B 20 mm.';b['entry'].append(other)
    with pytest.raises(ValueError):extract(b)

def test_explicit_text_refs_are_source_assertions_not_verified_identity_or_completion():
    from src.clinloop_engine.breast_extraction import extract_report
    from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
    p=PatientIdentity(SOURCE,'p');d=DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/r')),'1','Left breast mass A 10 mm. Specimen/a and BodyStructure/b and ServiceRequest/s are recorded for mass A. Biopsy of mass A is recommended.')
    r=extract_report(d);assert {l.kind for l in r.findings[0].mention.links}=={'target','specimen'}
    assert all(l.status=='source_asserted' for l in r.findings[0].mention.links)
    assert r.findings[0].references[0].patient==p
    assert not r.authorizes_closure
