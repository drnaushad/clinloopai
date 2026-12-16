"""Independent synthetic bilingual development counterexamples, frozen pre-fix."""
import unicodedata
import pytest
from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.breast_extraction import extract_report

def extract(text):
    patient=PatientIdentity(SourceIdentity('t14-independent-adversary','text'),'synthetic-p')
    revision=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/r')),'1',text)
    result=extract_report(revision)
    assert result.revision.original_text==text and result.authorizes_closure is False
    for finding in result.findings:
        spans=[finding.mention.evidence]+[x.evidence for x in finding.mention.links]
        for span in spans:assert text[span.start:span.end]==span.quote
    for action in result.actions:assert text[action.evidence.start:action.evidence.end]==action.evidence.quote
    return result

@pytest.mark.parametrize('text',[
    'No change in left breast mass A 12 mm.',
    '좌측 유방 종괴 A 12 mm 크기 변화 없음.',
])
def test_negation_of_change_is_not_negation_of_existing_mass(text):
    assert extract(text).findings[0].mention.assertion=='present'

@pytest.mark.parametrize('text',[
    '좌측 유방 종괴 A 악성을 배제할 수 없다.',
    '좌측 유방 종괴 A 악성을 배제하지 못함.',
])
def test_korean_cannot_exclude_stays_uncertain(text):
    assert extract(text).findings[0].mention.assertion=='uncertain'

@pytest.mark.parametrize('actions',[
    'Core needle biopsy or FNA of mass A is recommended.',
    '종괴 A 총생검 또는 세침흡인검사를 권고합니다.',
])
def test_alternative_action_scope_does_not_become_unconditional_last_action(actions):
    result=extract('Left breast mass A 12 mm. '+actions)
    assert len(result.actions)==2 and not result.obligations
    assert all(a.assertion in {'uncertain','conditional'} for a in result.actions)

@pytest.mark.parametrize('normalizer',[lambda t:t,lambda t:unicodedata.normalize('NFD',t)])
def test_original_reference_envelope_uses_original_unicode_offsets(normalizer):
    text=normalizer('좌측 유방 종괴 A 12 mm. 종괴 A Specimen/a 기록됨. 종괴 A Specimen/b 기록됨.')
    finding=extract(text).findings[0]
    link=finding.mention.links[0]
    assert link.status=='conflicting'
    assert {r.reference for r in link.references}=={'Specimen/a','Specimen/b'}
    assert 'Specimen/a' in link.evidence.quote and 'Specimen/b' in link.evidence.quote

def test_fullwidth_fhir_reference_cannot_be_forged_into_ascii_identity():
    finding=extract('좌측 유방 종괴 A 12 mm. 종괴 A Ｓｐｅｃｉｍｅｎ／ａ 기록됨.').findings[0]
    assert not finding.references and not finding.mention.links

def test_nfd_two_target_membership_does_not_mix_original_and_search_offsets():
    text=unicodedata.normalize('NFD','좌측 유방 종괴 A 12 mm. 좌측 유방 종괴 B 8 mm. 두 종괴 모두 생검을 권고합니다.')
    result=extract(text)
    assert len(result.findings)==2 and len(result.actions[0].finding_ids)==2
    assert len(result.obligations)==1 and result.obligations[0].coverage.mode=='all_explicit'

@pytest.mark.parametrize('text',[
    'Biopsy of mass A is recommended but not performed.',
    '종괴 A 생검을 권고하지만 시행하지 않았음.',
])
def test_unperformed_procedure_does_not_erase_unconditional_followup_need(text):
    result=extract('Left breast mass A 12 mm. '+text)
    assert result.actions[0].assertion=='recommended' and len(result.obligations)==1

def test_separate_historical_and_new_action_assertions_keep_their_scope():
    result=extract('Left breast mass A 12 mm. Core needle biopsy of mass A performed in 2020; FNA of mass A is recommended.')
    assert [(a.action,a.assertion) for a in result.actions]==[('core_needle_biopsy','historical'),('fine_needle_aspiration','recommended')]
    assert len(result.obligations)==1 and result.obligations[0].action=='fine_needle_aspiration'

@pytest.mark.parametrize('original,needle,quote',[
    (unicodedata.normalize('NFD','좌측 유방 생검 완료'),'유방',unicodedata.normalize('NFD','유방')),
    ('e\u0301 ＦＮＡ 시행함','FNA','ＦＮＡ'),
    ('Ａ e\u0301 biopsy completed','é','e\u0301'),
])
def test_normalized_view_interval_directly_maps_to_complete_original_clusters(original,needle,quote):
    from src.clinloop_engine.report_text import NormalizedView
    view=NormalizedView(original);start=view.text.index(needle);end=start+len(needle)
    a,b=view.interval(start,end)
    assert original[a:b]==quote
    assert (a,b)==(original.index(quote),original.index(quote)+len(quote))

@pytest.mark.parametrize('concept',[
    {'text':'Breast biopsy not performed'},
    {'text':'Breast core needle biopsy and fine needle aspiration'},
    {'text':'Breast biopsy','coding':[{'system':'http://example.invalid/unknown','code':'synthetic-unknown'}]},
])
@pytest.mark.parametrize('explicit',[False,True])
def test_semantic_veto_is_visible_as_feed_incompleteness_and_explicit_cannot_resurrect(concept,explicit):
    from src.clinloop_engine.fhir_ingest import bundle_to_events,CLINLOOP_EVENT_TYPE_URL
    procedure={'resourceType':'Procedure','id':'synthetic-procedure','subject':{'reference':'Patient/p'},'status':'completed','performedDateTime':'2026-11-01T12:00:00Z','code':concept}
    if explicit:procedure['extension']=[{'url':CLINLOOP_EVENT_TYPE_URL,'valueCode':'breast_biopsy'}]
    lab={'resourceType':'Observation','id':'synthetic-lab','subject':{'reference':'Patient/p'},'status':'final','effectiveDateTime':'2026-11-01T12:00:00Z','code':{'text':'Potassium','coding':[{'system':'http://loinc.org','code':'2823-3'}]},'valueQuantity':{'value':6.8,'unit':'mmol/L'},'interpretation':[{'coding':[{'code':'HH'}]}]}
    events,warnings=bundle_to_events([procedure,lab]);patient=events.get('p',[])
    assert warnings and all('synthetic-procedure' not in w for w in warnings)
    assert not any(e['event_type']=='breast_biopsy' and e['status']=='completed' for e in patient)
    assert patient and all(e['details'].get('review_note_all') for e in patient)
