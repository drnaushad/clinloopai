"""S04 development-only contracts frozen before opt-in implementation."""
from dataclasses import replace
from datetime import datetime,timezone
import pytest
from src.clinloop_engine.clinical_identity import *
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.target_intelligence import build_catalog,reconcile
S=SourceIdentity('s04-development','research',())
def make(text):return DocumentRevision(DocumentIdentity(SourceReference(PatientIdentity(S,'p'),'DiagnosticReport/development')),'v1',text)
def parse(text):
 r=make(text);c=build_catalog(r,profile='s04');return reconcile(r,c.id,profile='s04')

@pytest.mark.parametrize('kind,resource',[('target','BodyStructure'),('episode','Encounter'),('specimen','Specimen')])
def test_negated_identity_reference_remains_unknown(kind,resource):
 result=parse(f'Left breast mass A measures 10 mm. Mass A is not {resource}/wrong. Core biopsy of mass A recommended, Encounter/current.')
 assert all(not any(r.reference==resource+'/wrong' for r in l.references) for f in result.findings for l in f.mention.links if l.kind==kind)

@pytest.mark.parametrize('text',[
 'Left breast mass A and mass B. Core biopsy of mass A and mass B recommended; Encounter/current.',
 '좌측 유방 종괴 가와 종괴 나. 종괴 가와 나의 중심부 바늘 생검 권고; Encounter/current.'
])
def test_explicit_enumeration_keeps_independent_target_obligations(text):
 result=parse(text);assert len(result.findings)==2 and len(result.obligations)==2
 assert len({o.id for o in result.obligations})==2
 assert all(o.coverage.mode=='all_explicit' for o in result.obligations)
 assert all([r.reference for r in o.episode.references]==['Encounter/current'] for o in result.obligations)

@pytest.mark.parametrize('measurement,explicit',[(10,True),(12,False)])
def test_repeated_mentions_need_equal_explicit_source_target_and_consistent_assertions(measurement,explicit):
 result=parse(f'Left breast mass A measures 10 mm, BodyStructure/a.\nRECOMMENDATIONS\nLeft breast mass A measures {measurement} mm, BodyStructure/a. Core biopsy of mass A recommended; Encounter/current.')
 assert len(result.findings)==2 and len(result.obligations)==1
 assert (result.obligations[0].coverage.mode=='all_explicit') is explicit
 assert len({f.mention.id for f in result.findings})==2


def test_exact_deadline_in_recommendation_preserves_timezone_and_evidence():
 result=parse('Left breast mass A measures 10 mm. Core biopsy of mass A recommended by 2026-12-10T09:00:00+09:00, Encounter/current.')
 o=result.obligations[0];assert o.deadline.due_at==datetime(2026,12,10,tzinfo=timezone.utc)
 assert o.deadline.basis=='source_recommendation' and '2026-12-10T09:00:00+09:00' in o.deadline.evidence.quote
 assert result.to_dict()['obligations'][0]['due_at']==o.deadline.due_at.isoformat()


def test_unassociated_or_relative_deadline_is_not_borrowed():
 result=parse('Left breast mass A measures 10 mm. Core biopsy of mass A recommended. Due at 2026-12-10T09:00:00+09:00. Within 2 weeks.')
 assert result.obligations[0].deadline.due_at is None
 assert result.revision.original_text.endswith('Within 2 weeks.')


def test_bare_repeated_labels_do_not_authorize_aliasing():
 result=parse('Left breast mass A measures 10 mm. Left breast mass A measures 10 mm. Core biopsy of mass A recommended.')
 assert len(result.obligations)==1 and result.obligations[0].coverage.mode=='unresolved_group'
