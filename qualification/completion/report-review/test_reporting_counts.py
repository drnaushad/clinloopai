"""Independent handcount reporting checks; reads receipts, never reference text."""
import importlib.util
import json
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'qualification/completion_run'
MANUSCRIPT=ROOT/'qualification/completion/manuscript'
def load(p):return json.loads(p.read_text())

@pytest.fixture
def generated(tmp_path):
    spec=importlib.util.spec_from_file_location('independent_manuscript_build',MANUSCRIPT/'build.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.OUT=tmp_path
    module.build()
    return tmp_path


def test_generated_availability_counts_frozen_cells_once(generated):
    protocol=load(RUN/'protocol.json')
    records=[load(RUN/'actual'/(c['id']+'-record.json')) for c in protocol['cells']]
    expected=dict(planned=48,submissions=1,confirmed_generations=0,failed=1,unrun=47)
    assert len(records)==48
    assert sum(r.get('submission_attempted',False) for r in records)==1
    actual=load(generated/'measurement-availability.json')
    assert {k:actual[k] for k in expected}==expected


def test_missing_counters_remain_unknown(generated):
    observed=load(generated/'measurement-availability.json')
    assert observed['confirmed_prompt_tokens'] is None
    assert observed['confirmed_output_tokens'] is None
    assert observed['model_peak_memory_bytes'] is None


def test_all_unprocessed_model_references_still_count_as_fn():
    science=load(RUN/'scientific-results.json')
    assert science['actual_inference'] is False
    for model,data in science['models'].items():
        for arm,result in data['evaluation'].items():
            if arm=='rules-only':continue
            assert result['denominators']['eligible_cases']==10
            assert result['denominators']['reference_instances']==11
            assert result['processing_coverage']['processed']==0
            assert result['metrics']==dict(tp=0,fp=0,fn=11,precision=None,recall=0.0,f1=0.0)


def test_fresh_rule_and_language_denominators_retained():
    paired=load(RUN/'baseline-comparison.json')['results']['evaluation']['metrics']['arms']
    for arm,result in paired.items():
        assert [result['metrics'][k] for k in ('tp','fp','fn')]==[10,1,1]
        assert result['denominators']['eligible_cases']==10
        assert result['denominators']['reference_instances']==11
    rules=load(MANUSCRIPT/'rules-detail.json')
    assert rules['by_language']['en']['metrics']['fn']==1
    assert rules['by_language']['en']['denominators']['reference_instances']==5
    assert rules['by_language']['ko']['denominators']['reference_instances']==6
    assert rules['denominators']['closed_claims']==0
