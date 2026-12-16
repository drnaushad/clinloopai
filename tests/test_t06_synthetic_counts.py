"""The task-local count report must expose errors, not adjust references."""
import json
from pathlib import Path
from scripts.evaluate_t06_synthetic_extraction import evaluate
from src.clinloop_engine.breast_extraction import extract_report
from dataclasses import replace

REFERENCE=json.loads((Path(__file__).parent/'fixtures/r018_target_extraction_v1.json').read_text())

def test_raw_synthetic_denominators_and_bilingual_comparison():
    report,_=evaluate(REFERENCE)
    assert report['counts']['expected_mentions']==46
    assert report['counts']['expected_actions']==44
    assert report['counts']['expected_recommendations']==36
    assert report['counts']['processing_failures']==0
    assert report['bilingual_parity']['matched_pairs']==16

def test_wrong_link_and_processing_exception_are_reported():
    one={**REFERENCE,'cases':REFERENCE['cases'][:1]}
    def wrong(rev):
        r=extract_report(rev)
        return replace(r,actions=tuple(replace(a,finding_ids=()) for a in r.actions))
    report,_=evaluate(one,wrong)
    assert report['counts']['incorrect_recommendation_linkage']==1
    def fails(rev):raise ValueError('synthetic failure')
    report,_=evaluate(one,fails)
    assert report['counts']['processing_failures']==1 and report['counts']['extracted_mentions']==0
