import copy
import pytest
from src.clinloop_engine.safe_clinical_text import extract_safe_clinical_text, validate_safe_extraction

@pytest.mark.parametrize('key,value', [('start',False),('end',1.0)])
def test_mapping_numeric_types_cannot_be_forged(key,value):
 raw=b'<p>A</p>'
 result=copy.deepcopy(extract_safe_clinical_text(raw,'html'))
 result['safe_text']['mapping'][0][key]=value
 with pytest.raises(ValueError):validate_safe_extraction(raw,result)
