"""Local runner schema tests with fake byte transport; never contact a service."""
import importlib.util,json,time
from pathlib import Path
from test_s02_text_roundtrip import make


def load_run():
    spec=importlib.util.spec_from_file_location('s02_fake_transport_run',Path(__file__).resolve().parents[1]/'qualification/s02/run.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def test_baseline_model_transport_fields_cannot_self_attest(monkeypatch,tmp_path):
    m=load_run();_,rev=make('Recommend MRI.')
    parsed={'items':[],'abstain':False,'done':True,'done_reason':'stop'}
    transport={'model':'synthetic','done':True,'done_reason':'stop','response':json.dumps(parsed)}
    class Response:
        status_code=200
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def iter_content(self,*_):yield json.dumps(transport).encode()
    class Session:
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def post(self,*_,**__):return Response()
    monkeypatch.setattr(m.requests,'Session',Session);monkeypatch.setattr(m,'gpu',lambda:None)
    p={'prompts':{'baseline':{'prefix':'REPORT:\n','system':'synthetic'}},'options':{'num_predict':600,'num_ctx':8192},'per_call_seconds':1,'response_bytes':256000}
    runner=m.Runner('synthetic','a'*64,'baseline',rev,tmp_path,time.monotonic()+60,p)
    monkeypatch.setattr(runner,'checkpoint_identity',lambda:{'model':'synthetic','digest':'a'*64})
    got=runner({'id':'synthetic-chunk','start':0,'end':14,'text':'Recommend MRI.'})
    assert got['done'] is False
    record=json.loads((tmp_path/'synthetic-chunk-record.json').read_text())
    assert record['status']=='failed'
    assert record['response']==transport and record['parsed']==parsed


def test_request_has_failure_receipt_before_generation_can_be_interrupted(monkeypatch,tmp_path):
    m=load_run();_,rev=make('Recommend MRI.');observed=[]
    transport={'model':'synthetic','done':True,'done_reason':'stop','response':'{"items":[],"abstain":false}'}
    class Response:
        status_code=200
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def iter_content(self,*_):yield json.dumps(transport).encode()
    class Session:
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def post(self,*_,**__):
            path=tmp_path/'synthetic-chunk-record.json';observed.append(path.exists())
            if path.exists():
                initial=json.loads(path.read_text());assert initial['actual_inference'] is True and initial['status']!='structured'
            return Response()
    monkeypatch.setattr(m.requests,'Session',Session);monkeypatch.setattr(m,'gpu',lambda:None)
    p={'prompts':{'baseline':{'prefix':'REPORT:\n','system':'synthetic'}},'options':{'num_predict':600,'num_ctx':8192},'per_call_seconds':1,'response_bytes':256000}
    runner=m.Runner('synthetic','a'*64,'baseline',rev,tmp_path,time.monotonic()+60,p)
    monkeypatch.setattr(runner,'checkpoint_identity',lambda:{'model':'synthetic','digest':'a'*64})
    got=runner({'id':'synthetic-chunk','start':0,'end':14,'text':'Recommend MRI.'})
    assert observed==[True] and got['done'] is True
