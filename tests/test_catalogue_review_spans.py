from tests.test_catalogue_candidates import select
import pytest

C='critical_finding'

def test_anchor():
    prompt,r=select('CT angiography\nFindings: acute pulmonary embolism.',[(C,1)])
    assert '"span_id":2' in prompt and '"span_id":1' not in prompt
    assert not r['items'] and r['verification_incomplete']

def test_multiple_targets_require_review_even_if_only_one_selected():
    text='Left acute subdural hematoma.\r\n우측 급성 경막하출혈.'
    for n in [1,2]:
        _,r=select(text,[(C,n)])
        assert r['verification_incomplete'] and r['dropped']==0
        assert r['review_spans'][0]['span_id']==3-n
        x=r['review_spans'][0]
        assert text[x['source_start']:x['source_end']]==x['quote']
        assert x['human_review_required'] and not x['identity_verified']

def test_duplicate_proposal_never_means_equivalence():
    _,r=select('Left pneumothorax.\nRight pneumothorax.',[(C,1),(C,2)])
    assert len(r['items'])==1 and r['dropped']==1 and r['verification_incomplete']
    assert r['review_spans'][0]['proposed'] is True

@pytest.mark.parametrize('line',['No acute pulmonary embolism.', '과거 급성 폐색전증.', 'Acute pulmonary embolism cannot be excluded.'])
def test_veto_before_anchoring(line):
    prompt,r=select(line,[(C,1)])
    assert '"span_id":1' not in prompt and not r['items'] and not r['review_spans']

def test_compact_format_never_reassigns_wrong_line():
    from src.clinloop_engine.catalogue_evidence import read_catalogue
    def fake(prompt,system):
        assert 'critical_finding @ 2' in prompt and '"span_id":2' not in prompt
        return {'text':'{"items":[{"category":"critical_finding","span_id":1}]}'}
    fake.compact_catalogue=True
    r=read_catalogue('Study title\nAcute pulmonary embolism.',fake)
    assert r['selection_format']=='compact' and r['verification_incomplete']
    assert not r['items'] and r['dropped']==1
    assert r['review_spans'][0]['span_id']==2 and not r['review_spans'][0]['proposed']
