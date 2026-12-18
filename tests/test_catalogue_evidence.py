"""Synthetic only. No model calls."""
import json
import pytest
from src.clinloop_engine.catalogue_evidence import read_catalogue

def run(text,category,span=1):
    def answer(prompt,system):
        return {'model':'test','text':json.dumps({'items':[{'category':category,'span_id':span}]})}
    return read_catalogue(text,answer)

@pytest.mark.parametrize('text,category',[
    ('Acute pulmonary embolism.','critical_finding'),
    ('급성 경막하출혈이 확인됨.','critical_finding'),
    ('Invasive adenocarcinoma.','abnormal_pathology'),
    ('Refer to cardiology.','specialist_referral'),
    ('소화기내과 진료 권함.','specialist_referral'),
    ('Repeat CT in 6 months.','imaging_followup'),
    ('Core biopsy is recommended.','biopsy_or_workup')])
def test_grounded(text,category):
    r=run('Header\n'+text,category,2)
    assert r['available'] and not r['verification_incomplete']
    assert r['items'][0]['quote']==text and r['items'][0]['source_start']==7
    assert r['items'][0]['human_review_required']

@pytest.mark.parametrize('text,category',[
    ('Acute pulmonary embolism.','specialist_referral'),
    ('Discussed by telephone with cardiology.','specialist_referral'),
    ('신경과 당직의에게 유선 보고함.','specialist_referral'),
    ('No referral to neurology recommended.','specialist_referral'),
    ('If indicated, refer to surgery.','specialist_referral'),
    ('Dysplasia: not identified.','abnormal_pathology'),
    ('No carcinoma identified.','abnormal_pathology'),
    ('History of malignancy.','abnormal_pathology'),
    ('Specimen: skin biopsy.','biopsy_or_workup'),
    ('No acute pulmonary embolism.','critical_finding'),
    ('Previous acute pulmonary embolism.','critical_finding'),
    ('Acute pulmonary embolism.','imaging_followup'),
    ('Repeat CT not needed.','imaging_followup'),
    ('Acute pulmonary embolism.\nAcute pulmonary embolism.','critical_finding')])
def test_unsupported(text,category):
    r=run(text,category)
    assert not r['items'] and r['verification_incomplete'] and r['dropped']==1

@pytest.mark.parametrize('span',[0,-1,True,'1',2,1.0,None])
def test_invalid_id(span):
    r=run('Acute pulmonary embolism.','critical_finding',span)
    assert not r['items'] and not r['available']

def test_failure():
    for value in ('{}','{"items":[],"items":[]}', '{"items":[{"category":"critical_finding","span_id":1,"quote":"x"}]}'):
        assert not read_catalogue('test',lambda *_:{'text':value})['available']
    assert not read_catalogue('test',lambda *_:{'text':'{"items":[]}', 'done':False})['available']

def test_no_conflicting_system_instruction():
    prompts = []
    def capture(prompt, system):
        prompts.append(system)
        return {'text': '{"items":[]}'}
    read_catalogue('Synthetic test', capture)
    assert 'span_id' in prompts[0] and 'quoting it exactly' not in prompts[0]

@pytest.mark.parametrize('line', ['Suspected carcinoma.', 'Cannot exclude malignancy.',
                                  'Rule out lymphoma.', '악성 의심.', '선암 배제 어려움.'])
def test_uncertain_diagnosis(line):
    assert not run(line, 'abnormal_pathology')['items']
