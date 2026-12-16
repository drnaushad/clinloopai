"""Independent public-development acceptance contract, frozen before implementation.
No evaluation sources or model outputs are loaded by these tests.
"""
from pathlib import Path
from dataclasses import replace
from datetime import datetime
import importlib,json,sys
import pytest
Q=Path(__file__).resolve().parents[1]/'qualification/adaptive/reference'
sys.path.insert(0,str(Q))
from references import revision
from src.clinloop_engine.clinical_identity import ReferenceLink,SourceReference
DEV=json.loads((Q/'development.json').read_text())['cases']

def engine():
    name='src.clinloop_engine.adaptive_hybrid'
    assert importlib.util.find_spec(name) is not None,'Adaptive inactive module is not implemented'
    return importlib.import_module(name)

def projection(report):
    labels={f.mention.id:f.label for f in report.findings}
    out=[]
    for o in report.obligations:
        mentions=o.coverage.required_mentions
        label=labels.get(mentions[0].id) if len(mentions)==1 else None
        episode=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
        out.append((label,o.action,episode,o.deadline.due_at))
    return sorted(out,key=repr)

@pytest.mark.parametrize('c',DEV,ids=[c['id'] for c in DEV])
def test_public_context_grammar_exact_doc_obligations(c):
    rev=revision(c);report=engine().extract_rules(rev)
    expected=sorted([(a['label'],a['action'],a['episode'],datetime.fromisoformat(a['deadline']) if a['deadline'] else None) for a in c['reference_instances']],key=repr)
    assert projection(report)==expected
    assert report.revision==rev and report.revision.original_text==c['documents'][0]['text']
    assert report.extraction_profile=='adaptive'
    assert report.authorizes_closure is False
    for o in report.obligations:
        for evidence in [o.recommendation,o.episode.evidence,o.deadline.evidence]:
            if evidence is not None:assert rev.original_text[evidence.start:evidence.end]==evidence.quote

def test_merge_keeps_every_rule_when_inference_missing():
    e=engine();primary=e.extract_rules(revision(DEV[0]));supplemental=replace(primary,obligations=())
    out=e.merge_verified(primary,supplemental,inference_complete=False)
    assert tuple(o.id for o in out['report'].obligations)==tuple(o.id for o in primary.obligations)
    assert out['rules_complete'] is True and out['llm_complete'] is False
    assert out['combined_inference_complete'] is False and out['requires_review'] is True
    assert out['authorizes_closure'] is False

def test_exact_replay_deduplicates_and_never_authorizes_closure():
    e=engine();primary=e.extract_rules(revision(DEV[0]));out=e.merge_verified(primary,primary,inference_complete=True)
    assert {o.id for o in out['report'].obligations}=={o.id for o in primary.obligations}
    assert len(out['report'].obligations)==len(primary.obligations)
    assert out['combined_inference_complete'] is True and out['authorizes_closure'] is False

def test_supplemental_episode_conflict_cannot_replace_rule():
    e=engine();primary=e.extract_rules(revision(DEV[0]));old=primary.obligations[0]
    episode=ReferenceLink(primary.revision.patient,'episode','source_asserted',
        (SourceReference(primary.revision.patient,'Encounter/contradiction'),),old.episode.evidence)
    supplemental=replace(primary,obligations=(replace(old,episode=episode),))
    out=e.merge_verified(primary,supplemental,inference_complete=True)
    assert tuple(o.id for o in out['report'].obligations)==tuple(o.id for o in primary.obligations)
    assert out['requires_review'] is True and out['authorizes_closure'] is False

def test_cross_revision_or_nonadaptive_supplemental_is_refused():
    e=engine();primary=e.extract_rules(revision(DEV[0]));foreign=e.extract_rules(revision(DEV[1]))
    with pytest.raises(ValueError):e.merge_verified(primary,foreign,inference_complete=True)
    with pytest.raises(ValueError):e.merge_verified(primary,replace(primary,extraction_profile='s04'),inference_complete=True)
