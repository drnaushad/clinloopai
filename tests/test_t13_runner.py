"""Staged exclusive synthetic reference and prediction commitment round trip."""
from pathlib import Path
import importlib,json,shutil
import pytest
from test_t13_reference_integrity_acceptance import load
from test_t10_review_binding import repository
from scripts.clinical_review_packet import build


def api():return importlib.import_module('scripts.reference_study')


def test_staged_exclusive_intake_commit_score_and_tamper(tmp_path):
    packet,arms=load();p=tmp_path/'packet.json';a=tmp_path/'arms.json'
    p.write_text(json.dumps(packet));a.write_text(json.dumps(arms))
    study=tmp_path/'study';run=tmp_path/'committed.json';result=tmp_path/'result.json'
    api().prepare(p,study)
    api().commit(study,a,run)
    api().score(study,run,result,reps=20)
    data=json.loads(result.read_text());assert data['metrics']['arms']['candidate']['metrics']['fn']==4
    assert data['clinical_use_authorized'] is False
    before=result.read_bytes()
    with pytest.raises(FileExistsError):api().score(study,run,result,reps=20)
    assert result.read_bytes()==before
    with pytest.raises(FileExistsError):api().prepare(p,study)
    (study/'packet.json').write_text(json.dumps({**packet,'version':'other'}))
    with pytest.raises(ValueError):api().score(study,run,tmp_path/'invalid.json',reps=20)
    assert not (tmp_path/'invalid.json').exists()


def test_pending_ref_withholds_complete_cohort_metrics(tmp_path):
    packet,arms=load();packet['cases'][0]['adjudication']['state']='pending'
    p=tmp_path/'p.json';a=tmp_path/'a.json';p.write_text(json.dumps(packet));a.write_text(json.dumps(arms))
    api().prepare(p,tmp_path/'s');api().commit(tmp_path/'s',a,tmp_path/'c.json')
    with pytest.raises(ValueError):api().score(tmp_path/'s',tmp_path/'c.json',tmp_path/'result.json')
    assert not (tmp_path/'result.json').exists()

@pytest.mark.skipif(not shutil.which('git'),reason='Git required for exact source review')
@pytest.mark.parametrize('file',['src/validation/reference_integrity.py','scripts/reference_study.py'])
def test_t13_exact_source_review_remains_pending(tmp_path,file):
    base=repository(tmp_path);p=tmp_path/file;p.parent.mkdir(parents=True);p.write_text('SYNTHETIC=True\n')
    row=build(tmp_path,base)['files'][0]
    assert row['requires_clinician'] is True and row['decision']=='pending'


def test_prepared_packet_near_reader_limit_remains_re_readable(tmp_path):
    import hashlib
    packet,_=load()
    for document in packet['documents'][:4]:
        document['text']+=' X'*60000
        document['sha256']=hashlib.sha256(document['text'].encode()).hexdigest()
    def serialized():return json.dumps(packet,separators=(',',':'),ensure_ascii=False).encode()
    document=packet['documents'][4]
    document['text']+='Z'*(511000-len(serialized()))
    document['sha256']=hashlib.sha256(document['text'].encode()).hexdigest()
    path=tmp_path/'packet.json';path.write_bytes(serialized())
    assert len(path.read_bytes())==511000
    api().prepare(path,tmp_path/'study')
    loaded,_=api()._study(tmp_path/'study')
    assert loaded==packet
