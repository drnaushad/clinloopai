"""Additional fail-closed visibility cases, frozen before tightening grammar."""
import pytest
from src.clinloop_engine.safe_clinical_text import extract_safe_clinical_text

@pytest.mark.parametrize('kind,raw',[
 ('html',b'<span style="font-size: 1pt;">Tiny</span>'),
 ('html','<p>A\u202eB</p>'.encode()),
 ('html',b'<p>A<div>B</div>C</p>'),
 ('rtf',br'{\rtf1\ansi\fs0 Tiny}'),
 ('rtf',br'{\rtf1\ansi Visible\fonttbl hidden}'),
])
def test_ambiguous_visibility_refuses_entire_text(kind,raw):
 result=extract_safe_clinical_text(raw,kind)
 assert result['text']=='' and result['text_review_allowed'] is False
