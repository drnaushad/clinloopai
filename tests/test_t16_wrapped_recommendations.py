"""Soft line wraps stay derived; exact raw evidence and negation survive."""
import pytest
from tests.test_t16_independent_long_document import make
from src.clinloop_engine.long_document import process_document
from src.clinloop_engine.breast_extraction import extract_report


@pytest.mark.parametrize('action,assertion',[
 ('Core needle biopsy of\nmass A is recommended.','recommended'),
 ('Core needle biopsy of mass A is\nnot recommended.','negated'),
 ('종괴 A의 중심부바늘생검을\n권고합니다.','recommended'),
 ('종괴 A의 중심부바늘생검을\n시행하지 않았습니다.','negated')])
def test_supported_wrapped_action_uses_exact_multiline_quote(action,assertion):
    text=('좌측 유방 종괴 A 8 mm.\n' if '종괴' in action else 'Left breast mass A 8 mm.\n')+'SYNTHETIC archive.\n'*400+action
    env,rev=make(text);r=process_document(env,rev);facts=r.extraction.actions
    assert len(facts)==1 and facts[0].assertion==assertion
    assert '\n' in facts[0].evidence.quote and text[facts[0].evidence.start:facts[0].evidence.end]==facts[0].evidence.quote
    assert len(r.extraction.obligations)==(1 if assertion=='recommended' else 0)
    assert r.extraction.revision.original_text==text and r.to_dict()['authorizes_closure'] is False


def test_blank_lines_and_section_boundaries_cannot_supply_a_missing_predicate():
    text='Left breast mass A 8 mm.\nCore needle biopsy of\n\nImpression:\nmass A is recommended.'
    env,rev=make(text);r=process_document(env,rev)
    assert not r.extraction.obligations
    assert not extract_report(rev).obligations
