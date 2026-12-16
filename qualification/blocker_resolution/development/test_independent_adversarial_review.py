"""Review counterexamples: lexical normalization must preserve anatomy vetoes."""
import sys,unicodedata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import pytest
from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.target_intelligence import build_catalog,reconcile

def check(text):
 p=PatientIdentity(SourceIdentity('independent-review-tests','synthetic'),'p')
 rev=DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/review')),'v1',text)
 cat=build_catalog(rev,profile='s04');out=reconcile(rev,cat.id,profile='s04')
 assert all(text[e['start']:e['end']]==e['quote'] for e in cat.to_dict()['evidence'].values())
 assert not out.authorizes_closure
 assert not cat.candidates
 assert [o.coverage.mode for o in out.obligations]==['unresolved_group']

@pytest.mark.parametrize('form',['NFC','NFD'])
@pytest.mark.parametrize('side',['우측','좌측 우측'])
def test_canonical_korean_action_side_veto_is_preserved(form,side):
 check(unicodedata.normalize(form,f'좌측 유방 종괴 가 9 mm. {side} 종괴 가의 총생검 권고; Encounter/current.'))

@pytest.mark.parametrize('prefix',['Right core biopsy','Ｒｉｇｈｔ ｃｏｒｅ ｂｉｏｐｓｙ'])
def test_compatibility_english_action_side_veto_is_preserved(prefix):
 check(f'Left breast mass A 9 mm. {prefix} of mass A recommended; Encounter/current.')

@pytest.mark.parametrize('form',['NFC','NFD'])
@pytest.mark.parametrize('case',['negative-target','conflicting-target','alternative','negative-episode'])
def test_normalized_korean_identity_vetoes(form,case):
 texts={
  'negative-target':'좌측 유방 종괴 가 9 mm. 종괴 가는 BodyStructure/a 아님. 종괴 가의 총생검 권고; Encounter/current.',
  'conflicting-target':'좌측 유방 종괴 가 9 mm, BodyStructure/a. 종괴 가는 BodyStructure/b. 종괴 가의 총생검 권고; Encounter/current.',
  'alternative':'좌측 유방 종괴 가 9 mm. 우측 유방 종괴 나 8 mm. 종괴 가 또는 종괴 나의 총생검 권고; Encounter/current.',
  'negative-episode':'좌측 유방 종괴 가 9 mm. 종괴 가의 총생검 권고; 진료에피소드: Encounter/current 아님.'}
 check(unicodedata.normalize(form,texts[case]))

@pytest.mark.parametrize('identity',['BodyStructure/ａ','BodyStructure/a가','BodyStructure/'+'a'*65])
def test_lexical_normalization_cannot_repair_invalid_original_target_identity(identity):
 check(f'Left breast mass A 9 mm, {identity}. Ｃｏｒｅ ｂｉｏｐｓｙ of mass A recommended; Encounter/current.')

@pytest.mark.parametrize('form',['NFC','NFD'])
def test_original_ascii_resource_identity_is_not_case_folded_or_reconstructed(form):
 text=unicodedata.normalize(form,'좌측 유방 종괴 가 9 mm, BodyStructure/Case-A. 종괴 가의 총생검 권고; 진료에피소드: Encounter/Case-E.')
 p=PatientIdentity(SourceIdentity('independent-review-identity','synthetic'),'p')
 rev=DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/review')),'v1',text)
 cat=build_catalog(rev,profile='s04');out=reconcile(rev,cat.id,profile='s04')
 assert len(cat.candidates)==1
 assert [r.reference for o in out.obligations for r in o.episode.references]==['Encounter/Case-E']
 assert [r.reference for f in out.findings for l in f.mention.links if l.kind=='target' for r in l.references]==['BodyStructure/Case-A']
 assert all(text[e['start']:e['end']]==e['quote'] for e in cat.to_dict()['evidence'].values())
 assert build_catalog(rev,profile='s04').to_dict()==cat.to_dict()
 assert not out.authorizes_closure
