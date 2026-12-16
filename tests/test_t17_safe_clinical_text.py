"""Frozen development cases; independently of parser implementation."""
import copy
import hashlib
import pytest
from src.clinloop_engine.safe_clinical_text import extract_safe_clinical_text, validate_safe_extraction

@pytest.mark.parametrize('kind,raw,expected',[
 ('html','<div>결절 &amp; e\u0301</div><div>Review &#x1F600;</div>'.encode(), '결절 & e\u0301\nReview 😀\n'),
 ('html',b'<div class="fmtConv" style="line-height: normal; font-family: Arial; widows: 1; orphans: 1;"><div style="text-align: left; max-width: 100%;" data-paragraph="0"><span style="font-size: 11pt; font-family: \'SEGOE UI\', monospace; color: #000000;" lang="en">SYNTHETIC recommendation</span></div></div>', 'SYNTHETIC recommendation\n\n'),
 ('rtf',br'{\rtf1\ansi\uc1 Follow \u44208?\u51208?\par Review \{A\} \\}', 'Follow 결절\nReview {A} \\'),
 ('rtf',br'{\rtf1\epicV12101\ansi\spltpgpar\jexpand\noxlattoyen\deflang1033\deflangfe1033\deff1{\fonttbl{\f1\fcharset0\fmodern SEGOE UI;}}\sectd\headery720\footery720\pard\plain\ltrch\lang1033\fs22 SYNTHETIC status}', 'SYNTHETIC status'),
])
def test_complete_mapping(kind,raw,expected):
 out=extract_safe_clinical_text(raw,kind)
 assert out['text']==expected
 assert out['extraction_complete'] is True
 assert out['source_document_complete']=='unknown'
 assert out['sha256']==hashlib.sha256(raw).hexdigest()
 assert validate_safe_extraction(raw,out) is None
 mapping=out['safe_text']['mapping']
 assert len(mapping)==len(expected)
 for i,m in enumerate(mapping):
  assert (m['start'],m['end'])==(i,i+1)
  assert 0<=m['byte_start']<m['byte_end']<=len(raw)
 # Every decoded literal is tied to its exact original byte interval.
 for c,m in zip(expected,mapping):
  if m['kind']=='literal':assert raw[m['byte_start']:m['byte_end']].decode('utf8')==c
 forged=copy.deepcopy(out);forged['safe_text']['mapping'][0]['byte_start']=len(raw)
 with pytest.raises(ValueError):validate_safe_extraction(raw,forged)

@pytest.mark.parametrize('kind,raw',[
 ('html',b'<div>Read<script>hidden()</script></div>'),
 ('html',b'<div style="display:none">Hidden</div>'),
 ('html',b'<div hidden>Hidden</div>'),
 ('html',b'<a href="https://invalid.test">Active</a>'),
 ('html',b'<img src="invalid">'),
 ('html',b'<div class="unknown">Maybe hidden</div>'),
 ('html',b'<div>Incomplete'),
 ('html',b'<div>&unknown;</div>'),
 ('rtf',br'{\rtf1\ansi visible{\*\comment hidden}}'),
 ('rtf',br'{\rtf1\ansi visible\v hidden}'),
 ('rtf',br'{\rtf1\ansi{\object payload}visible}'),
 ('rtf',br'{\rtf1\ansi\uc1\u44208X}'),
 ('rtf',br'{\rtf1\ansi text'),
 ('rtf',br'{\rtf1\ansi\ansicpg949 text}'),
])
def test_fail_closed(kind,raw):
 out=extract_safe_clinical_text(raw,kind)
 assert out['text']=='' and out['pages']==[]
 assert out['extraction_complete'] is False and out['text_review_allowed'] is False
 assert out['safe_text']['status'] in {'unsupported','incomplete'}
 assert out['safe_text']['mapping']==[]
 assert out['sha256']==hashlib.sha256(raw).hexdigest()


def test_limits_and_wrong_types():
 for raw in [b'',b'x'*(5*1024*1024+1),b'<div>'+b'a'*120001+b'</div>']:
  out=extract_safe_clinical_text(raw,'html');assert not out['text_review_allowed']
 with pytest.raises(ValueError):extract_safe_clinical_text('bad','html')
 with pytest.raises(ValueError):extract_safe_clinical_text(b'text','xml')
