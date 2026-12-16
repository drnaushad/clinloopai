"""Synthetic review fixtures only; sealed references are never used as test cases."""
from pathlib import Path
from types import ModuleType,SimpleNamespace
import importlib.util,sys,json,hashlib,os
import pytest
R=Path(__file__).resolve().parents[3]
Q=Path(os.environ.get('COMPLETION_REVIEW_HARNESS',str(R/'qualification/completion_run')))

def save(path,value):path.write_text(json.dumps(value)+'\n')

@pytest.fixture
def modules(monkeypatch):
    fake=ModuleType('references');fake.CASES=[];fake.revision=lambda c:c;fake.item=lambda *a,**k:None;fake.source=lambda c:None;fake.save=save
    monkeypatch.setitem(sys.modules,'references',fake)
    out=[]
    for name in ['inference','evaluate']:
        spec=importlib.util.spec_from_file_location(name,Q/(name+'.py'));m=importlib.util.module_from_spec(spec);monkeypatch.setitem(sys.modules,name,m);spec.loader.exec_module(m);out.append(m)
    return out

def test_fresh_freeze_identical_10case_primary_cohort_and_eight_repeats(modules,monkeypatch,tmp_path):
    inf,_=modules;cases=[dict(id=f'SYN-REVIEW-{i}',split='evaluation',language='en' if i%2==0 else 'ko') for i in range(10)]
    monkeypatch.setattr(inf,'CASES',cases);monkeypatch.setattr(inf,'Q',tmp_path);monkeypatch.setattr(inf,'hashes',lambda:{})
    monkeypatch.setattr(inf,'build_manifest',lambda c:dict(id='m-'+c['id'],revision_id='r-'+c['id'],original_text='Synthetic review placeholder.',spans=[]))
    inf.freeze();p=json.loads((tmp_path/'protocol.json').read_text());cells=p['cells'];assert len(cells)==48 and p['request_max']==48
    assert len([c for c in cells if c['repeat']])==8
    for model in p['models']:
        own=[c for c in cells if c['model']==model];assert len(own)==12
        assert {c['case_id'] for c in own if not c['repeat']}=={c['id'] for c in cases}
        assert len([c for c in own if c['repeat']])==2
    assert [len({c['case_id'] for c in cells if c['block']==b}) for b in range(4)]==[3,3,3,1]
    assert '3/3/3/1' in p['counterbalance']
    assert (p['per_call_seconds'],p['per_model_seconds'],p['total_seconds'],p['retries'])==(30,240,960,0)
    with pytest.raises(AssertionError):inf.freeze()

def test_source_mutation_refuses_run_before_any_request(modules,monkeypatch,tmp_path):
    inf,_=modules;root=tmp_path/'snapshot';src=root/'src';src.mkdir(parents=True);unit=src/'synthetic.py';unit.write_text('VALUE=1\n');q=root/'qualification/completion_run';q.mkdir(parents=True)
    for n in ['inference.py','bounded_process.py','references.py','evaluate.py','reference-packet-independent.json','frozen-reference.json','frozen-manifest.json']:(q/n).write_text('synthetic placeholder\n')
    monkeypatch.setattr(inf,'R',root);monkeypatch.setattr(inf,'Q',q);before=inf.hashes();unit.write_text('VALUE=2\n');assert before!=inf.hashes()
    save(q/'protocol.json',dict(source_hashes=before,cells=[]))
    monkeypatch.setattr(inf,'execute',lambda *a,**k:pytest.fail('process submitted despite source drift'))
    monkeypatch.setattr(inf.requests,'Session',lambda:pytest.fail('session created despite source drift'))
    with pytest.raises(AssertionError):inf.run()
    with pytest.raises(AssertionError):inf.worker('000')
    assert not (q/'actual').exists()

def synthetic_packet():
    from src.validation.reference_integrity import digest
    docs=[];cases=[]
    for i in range(10):
        id=f'SYN-REVIEW-{i}';text=f'Independent synthetic reviewer source {i}.';source=f'review-source-{i}';patient=f'review-patient-{i}'
        doc=dict(id=id,site=f'review-site-{i}',source=source,patient=patient,document_group=f'review-document-{i}',version='opaque',text=text,sha256=hashlib.sha256(text.encode()).hexdigest(),language='en' if i%2==0 else 'ko',completeness='complete');docs.append(doc)
        item=dict(id=id+'-ref',rule='SYN-REVIEW',source=source,patient=patient,finding=f'target-{i}' if i!=9 else None,action='sampling',episode=f'episode-{i}',milestone='performed',grounded=True,coverage='unresolved',closed=False,deadline=None,workflow=None)
        ref=dict(id=id,patient_group=patient,language=doc['language'],instances=[item]);h=digest(ref)
        cases.append(dict(id=id,partition='evaluation',patient_group=patient,template_family=f'review-template-{i}',document_ids=[id],reference=ref,evidence={item['id']:[dict(document_id=id,start=0,end=len(text),quote=text)]},annotations=[dict(reviewer_id='simulated-slot-'+str(j),origin='synthetic_engineering',independent=True,reference_sha256=h) for j in [1,2]],adjudication=dict(state='resolved_synthetic',reviewer_id='simulated-resolution',reference_sha256=h,rationale='Handcrafted engineering fixture; reviewer slots simulated, no clinical adjudication.')))
    return dict(schema_version=1,synthetic_only=True,dataset_id='independent-harness-review-only',version='1',purpose='sealed_simulation',partition_axes=['patient','document','site','template'],governance=dict(human_qualification='pending',study_authorization='pending',clinical_use_authorized=False),documents=docs,cases=cases)

def test_failed_unrun_models_retain_same_entire_eligible_cohort(modules,monkeypatch,tmp_path):
    inf,ev=modules
    from src.validation.reference_integrity import freeze_reference
    p=synthetic_packet();manifest=freeze_reference(p);save(tmp_path/'frozen-reference.json',p);save(tmp_path/'frozen-manifest.json',manifest)
    cases=[dict(id=c['id'],split='evaluation') for c in p['cases']];monkeypatch.setattr(ev,'CASES',cases);monkeypatch.setattr(ev,'Q',tmp_path);monkeypatch.setattr(inf,'hashes',lambda:{})
    monkeypatch.setattr(ev,'build_manifest',lambda c:dict(id='m-'+c['id'],revision_id='r-'+c['id']))
    monkeypatch.setattr(ev.target,'build_catalog',lambda *a,**k:SimpleNamespace(id='synthetic-catalog'))
    monkeypatch.setattr(ev.target,'reconcile',lambda *a,**k:None);monkeypatch.setattr(ev,'rules',lambda *a,**k:dict(status='accepted',instances=[]))
    cells=[];actual=tmp_path/'actual';actual.mkdir()
    for model in inf.MODELS:
        for i,c in enumerate(cases):
            id=str(len(cells));cell=dict(id=id,model=model,case_id=c['id'],repeat=False,profile='aliases',manifest_id='m-'+c['id'],revision_id='r-'+c['id']);cells.append(cell);record={**cell,'status':'failed' if i%2==0 else 'unrun','actual_inference':False}
            if record['status']=='failed':
                save(actual/(id+'-request.json'),cell);(actual/(id+'-response.bytes')).write_bytes(b'');record.update(response_bytes=0,response_sha256=hashlib.sha256(b'').hexdigest())
            save(actual/(id+'-record.json'),record)
    save(tmp_path/'protocol.json',dict(models=inf.MODELS,cells=cells,source_hashes={}))
    ev.run();result=json.loads((tmp_path/'scientific-results.json').read_text());assert result['actual_inference'] is False
    for model in result['models'].values():
        arms=model['evaluation'];assert len(arms)==6
        for a in arms.values():assert a['denominators']['eligible_cases']==10 and a['metrics']['fn']==10 and a['metrics']['tp']==0 and a['metrics']['fp']==0
