"""Independent post-implementation adversarial probes; synthetic only."""
import json
import pytest
from src.clinloop_engine import quote_locator as q
from src.clinloop_engine import research_second_reader as t11
from src.clinloop_engine.long_document import plan_document, _verify_output
from test_t16_independent_long_document import make

P={'category':'imaging_followup','action':'mri','quote':'MRI is recommended'}

def test_real_chunk_boundary_must_not_erase_full_original_negation():
    text='x'*4996+' No MRI is recommended.'
    env,rev=make(text)
    chunk=plan_document(env,rev).to_dict()['chunks'][1]
    assert chunk['start']==5000 and chunk['text']=='MRI is recommended.'
    # The unchanged whole-source T11 gate refuses the exact same assertion.
    global_item={**P,'start':5000,'end':5018}
    model=lambda *_:{'done':True,'done_reason':'stop','text':json.dumps({'items':[global_item],'abstain':False})}
    assert t11.read_instances(text,model,source=rev.patient.source,patient_id='p',report_id='r',version='1')['items']==[]
    # The S02 adapter must refuse before a truncated T16 verifier loses "No".
    with pytest.raises(ValueError):
        output=q.localize_chunk_output(rev,chunk,{'items':[P],'abstain':False})
        _verify_output(output,chunk,rev)

@pytest.mark.parametrize('change',[{'done':False},{'done_reason':'length'},{'items':[],'abstain':False,'closed':True}])
def test_chunk_adapter_refuses_transport_and_extra_schema_fields(change):
    _,rev=make('Recommend MRI.')
    chunk={'start':0,'end':len(rev.original_text),'text':rev.original_text}
    parsed={'items':[{'category':'imaging_followup','action':'mri','quote':'Recommend MRI'}],'abstain':False,**change}
    with pytest.raises(ValueError):q.localize_chunk_output(rev,chunk,parsed)

@pytest.mark.parametrize('quote',['Recommend MRI','MRI. Recommend'])
def test_global_nonunique_and_cross_boundary_quotes_refused(quote):
    text='Recommend MRI. Recommend MRI.';_,rev=make(text)
    chunk={'start':0,'end':14,'text':text[:14]}
    with pytest.raises(ValueError):q.localize_chunk_output(rev,chunk,{'items':[{**P,'quote':quote}],'abstain':False})


def test_altered_chunk_text_cannot_bind_stale_revision():
    _,rev=make('Recommend MRI.')
    with pytest.raises(ValueError):q.localize_chunk_output(rev,{'start':0,'end':14,'text':'Recommend CT. '},{'items':[],'abstain':False})


def test_checkpoint_change_and_redaction_keep_existing_t11_refusal():
    text='Recommend MRI.';_,rev=make(text)
    class Model:
        count=0
        def checkpoint_identity(self):
            self.count+=1
            return {'model':'synthetic','digest':('a' if self.count==1 else 'b')*64}
        def __call__(self,*_):return {'done':True,'done_reason':'stop','model':'synthetic','text':json.dumps({'items':[{'category':'imaging_followup','action':'mri','quote':'Recommend MRI'}],'abstain':False})}
    out=q.read_localized_instances(text,Model(),source=rev.patient.source,patient_id='p',report_id='r',version='1')
    assert out['available'] is False and out['items']==[]
    called=[]
    def forbidden(*_):called.append(True);raise AssertionError('redacted text reached model')
    out=q.read_localized_instances('Alice Recommend MRI.',forbidden,source=rev.patient.source,patient_id='p',report_id='r',version='1',names=['Alice'])
    assert out['available'] is False and out['items']==[] and called==[]
