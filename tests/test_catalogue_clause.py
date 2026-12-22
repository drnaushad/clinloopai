import pytest
from tests.test_catalogue_candidates import select
C='critical_finding'

@pytest.mark.parametrize('suffix',['흉수 없음.', '기흉이 없다.', 'Pleural effusion is not seen.'])
def test_separate_negative(suffix):
    line='주 폐동맥에 급성 폐색전증이 관찰됩니다.'
    t=line+'\r\n'+suffix
    _,r=select(t,[(C,1)])
    assert r['items'][0]['quote']==line and r['items'][0]['source_end']==len(line)

@pytest.mark.parametrize('t',[
 '급성 폐색전증.\n없음.', '급성 폐색전증.\n폐색전증 없음.',
 '급성 폐색전증.\n정정: 폐색전증 없음.', '급성 폐색전증.\n흉수 및 폐색전증 없음.',
 '급성 폐색전증\n흉수 없음.', '급성 폐색전증.\n흉수 없음. 폐색전증 없음.',
 '급성 폐색전증 의심.\n흉수 없음.', '급성 폐색전증 없음.\n기흉 없음.',
 '기흉.\n기흉 없음.', '급성 폐색전증 및 기흉.\n기흉 없음.'])
def test_do_not_override_negation(t):
    _,r=select(t,[(C,1)])
    assert not r['items'] and r['verification_incomplete']

@pytest.mark.parametrize('tail',[
    'not visualized.', 'Not confirmed on review.', 'was not identified.',
    'is excluded.', 'has been ruled out.', 'not demonstrated.',
    '정정: 해당 소견은 없음.', '재평가 후 배제함.', 'Correction: normal study.',
    'amended report: finding retracted.', '없습니다.', '관찰되지 않음.'])
def test_negative_continuation(tail):
    _,r=select('Acute pulmonary embolism\r\n\n'+tail,[(C,1)])
    assert not r['items'] and r['verification_incomplete'] and r['dropped']==1
