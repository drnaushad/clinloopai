"""Supplemental adversarial regressions: valid runner and conflicting action assertions."""
import json
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('t16_ref_helpers',Path(__file__).with_name('test_t16_independent_long_document.py'))
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)


def test_valid_empty_runner_is_successful_processing_not_failure():
    env,rev=helpers.make('SYNTHETIC left breast mass A 11 mm.')
    def runner(chunk):return {'done':True,'done_reason':'stop','items':[],'abstain':False}
    result=helpers.api().process_document(env,rev,runner=runner).to_dict()
    assert result['status']=='complete'
    assert result['processed_coverage']['rate']==1
    assert len(result['chunk_receipts'])==1 and result['chunk_receipts'][0]['status']=='complete'


def test_valid_biopsy_runner_keeps_full_original_offsets_review_only_unresolved_target():
    text='Archive note.\n'*550+'Left breast mass A 11 mm.\nCore needle biopsy of mass A is recommended.'
    env,rev=helpers.make(text)
    quote='Core needle biopsy of mass A is recommended'
    def runner(chunk):
        start=chunk['text'].find(quote)
        return {'done':True,'done_reason':'stop','items':[] if start<0 else [{'start':start,'end':start+len(quote),'quote':quote,'action':'biopsy','category':'biopsy_or_workup'}],'abstain':False}
    result=helpers.api().process_document(env,rev,runner=runner).to_dict()
    assert result['status']=='complete'
    assert len(result['second_reader_proposals'])==1
    p=result['second_reader_proposals'][0]
    assert (p['start'],p['end'],p['quote'])==(text.index(quote),text.index(quote)+len(quote),quote)
    assert p['target_identity']=='unresolved' and p['review_only'] is True
    assert p['action']=='biopsy' and p['category']=='biopsy_or_workup'
    assert result['extraction']['actions'][0]['action']=='core_needle_biopsy'
    assert result['authorizes_closure'] is False


def test_completed_vs_negated_same_action_target_is_visible_contradiction():
    text='Left breast mass A 11 mm. Core needle biopsy of mass A was performed.\n'+'Archive note.\n'*550+'Core needle biopsy of mass A was not performed.'
    env,rev=helpers.make(text)
    result=helpers.api().process_document(env,rev).to_dict()
    assert [a['assertion'] for a in result['extraction']['actions']]==['completed','negated']
    assert result['contradictory_assertions']
    assert result['reconciliation_state']=='requires_review'
    assert result['authorizes_closure'] is False
