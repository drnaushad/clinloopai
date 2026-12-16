"""Development-only counterexamples frozen before repair; never clinical labels."""
import unicodedata
import pytest
from src.clinloop_engine.breast_semantics import assertion
from src.clinloop_engine.target_intelligence import build_catalog,reconcile
from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity

@pytest.mark.parametrize('text',[
 'Core biopsy is not advised','Core biopsy is not yet advised',
 'Core biopsy has not been advised','Core biopsy is not recommended',
 'Core biopsy is not suggested','종괴 가의 총생검 권장하지 않았습니다',
 '종괴 가의 총생검 추천하지 않습니다','종괴 가의 총생검 권고하지 않습니다',
])
def test_supported_recommendation_negation_is_not_positive(text):
 assert assertion(text)=='negated'

@pytest.mark.parametrize('text,expected',[
 ('Core biopsy is advised','recommended'),
 ('총생검 권장합니다','recommended'),
 ('If needed, core biopsy is not advised','conditional'),
 ('Core biopsy may be advised','uncertain'),
 ('Core biopsy not advised but FNA advised','uncertain'),
])
def test_negative_alias_repair_does_not_flatten_assertion_scope(text,expected):
 assert assertion(text)==expected

def extract(text):
 patient=PatientIdentity(SourceIdentity('blocker-development','synthetic'),'p')
 revision=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/r')),'v1',text)
 catalog=build_catalog(revision,profile='s04')
 return revision,catalog,reconcile(revision,catalog.id,profile='s04')

@pytest.mark.parametrize('form',['NFC','NFD'])
@pytest.mark.parametrize('negative',[False,True])
def test_canonical_korean_label_keeps_original_evidence_and_assertion(form,negative):
 text=unicodedata.normalize(form,'🩺 소견: 좌측 유방 종괴 가 9 mm, BodyStructure/source-a. 종괴 가의 세침흡인검사 '+('권장하지 않습니다' if negative else '권장')+'; 진료에피소드: Encounter/visit-a.')
 rev,catalog,result=extract(text)
 assert len(catalog.candidates)==(0 if negative else 1)
 assert len(result.obligations)==(0 if negative else 1)
 if not negative:
  assert result.obligations[0].coverage.mode=='all_explicit'
  assert [r.reference for r in result.obligations[0].episode.references]==['Encounter/visit-a']
 assert rev.original_text==text and not result.authorizes_closure
 assert all(text[e['start']:e['end']]==e['quote'] for e in catalog.to_dict()['evidence'].values())

def test_canonical_label_does_not_normalize_resource_identity():
 text=unicodedata.normalize('NFD','소견: 유방 종괴 가 9 mm, BodyStructure/가. 종괴 가의 총생검 권고; Encounter/가.')
 _,catalog,result=extract(text)
 # FHIR resource IDs are ASCII by the authoritative T05 contract.
 # Search normalization must not turn invalid IDs into identity mappings.
 assert not catalog.candidates
 assert not result.obligations[0].episode.references
 assert result.obligations[0].coverage.mode=='unresolved_group'

@pytest.mark.parametrize('cue',['아니','불확실'])
def test_nfd_negative_or_uncertain_identity_does_not_gain_candidate(cue):
 text=unicodedata.normalize('NFD','소견: 유방 종괴 가 9 mm, '+cue+' BodyStructure/source-a. 종괴 가의 총생검 권고; Encounter/visit-a.')
 _,catalog,_=extract(text)
 assert not catalog.candidates

@pytest.mark.parametrize('text',[
 unicodedata.normalize('NFD','좌측 유방 종괴 가 9 mm. 우측 종괴 가의 총생검 권고; Encounter/current.'),
 'Left breast mass A 9 mm. Ｒｉｇｈｔ ｃｏｒｅ ｂｉｏｐｓｙ of mass A recommended; Encounter/current.',
 unicodedata.normalize('NFD','좌측 유방 종괴 가 9 mm. 좌측 및 우측 종괴 가의 총생검 권고; Encounter/current.'),
])
def test_normalized_laterality_conflict_is_still_a_veto(text):
 _,catalog,result=extract(text)
 assert not catalog.candidates
 assert all(o.coverage.mode=='unresolved_group' for o in result.obligations)
