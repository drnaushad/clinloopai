"""Independent preimplementation offline archive contract; synthetic inputs only."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import importlib.util,sys,json,os,copy
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.research_worklist import ResearchWorklist

ROOT=Path(__file__).resolve().parents[3]
PATH=ROOT/'qualification/completion/performance/component_store.py'
SOURCE=SourceIdentity('independent-component-review','research')
AS_OF=datetime(2032,5,6,tzinfo=timezone.utc)

def api():
    assert PATH.is_file(),'Offline component-store prototype not implemented yet'
    sys.path.insert(0,str(PATH.parent));spec=importlib.util.spec_from_file_location('independent_component_store',PATH);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m

def resources(count=2):
    return [dict(resourceType='Patient',id='synthetic-p',meta={'versionId':'initial'})]+[dict(resourceType='DiagnosticReport',id=f'review-{i:03d}',meta={'versionId':'initial'},status='final',subject={'reference':'Patient/synthetic-p'},issued='2032-04-01T00:00:00Z',conclusion=f'Left breast mass Z measures {i+3} mm. Core biopsy of mass Z recommended.') for i in range(count)]

def build(m,root,rows=None,expected=None):return m.build_archive(root,resources() if rows is None else rows,SOURCE,'synthetic-p',as_of=AS_OF,expected_generation=expected)
def archive(m,root):return m.Archive(root,SOURCE,'synthetic-p')
def manifest(root):
    generation=(root/'HEAD').read_text().strip();directory=root/'generations'/generation;return directory,json.loads((directory/'manifest.json').read_text())
def all_items(a):
    items=[];cursor=None
    for _ in range(20):
        page=a.summary(cursor=cursor,limit=1);items+=page['items'];cursor=page['next_cursor']
        if cursor is None:return items
    pytest.fail('Pagination did not terminate')

def test_exact_child_t07_t08_t09_summary_identity_and_evidence(tmp_path,monkeypatch):
    m=api();monkeypatch.setattr(m.planner,'MAX_REPORTS_PER_COMPONENT',1);rows=resources();root=tmp_path/'archive';generation=build(m,root,rows);a=archive(m,root);page=a.summary(limit=100)
    assert page['schema']=='clinloop.completion.aggregate.v1' and page['view_id']==generation
    assert page['patient_id']=='synthetic-p' and page['source_namespace']==SOURCE.key
    assert page['clinical_use_authorized'] is False and page['authorizes_closure'] is False
    expected=[];witness={}
    for i,report in enumerate(rows[1:]):
        component=[rows[0],report];bundle=dict(resourceType='Bundle',type='collection',entry=[{'resource':r} for r in component]);snapshot=analyse_snapshot(bundle,SOURCE,'synthetic-p',as_of=AS_OF,extraction_profile='s04')
        seed=tmp_path/f'oracle-{i}.db';legacy=LoopStore(str(seed),source_identity=SOURCE);legacy._db.close();copied=tmp_path/f'oracle-copy-{i}.db';migrate_copy(seed,copied,SOURCE);store=ResearchInstanceStore(str(copied),SOURCE)
        try:
            store.ingest(snapshot,expected_head=None);w=ResearchWorklist(store);items=w.summary('synthetic-p',limit=100)['items'];expected.extend(items)
            for item in items:witness[item['obligation_id']]=w.evidence('synthetic-p',item['obligation_id'],snapshot_id=item['latest_snapshot_id'],limit=48000)
        finally:store.close()
    assert page['items']==sorted(expected,key=lambda x:x['obligation_id']) and page['total']==2
    for item in page['items']:assert a.evidence(item['obligation_id'],snapshot_id=item['latest_snapshot_id'],limit=48000)==witness[item['obligation_id']]
    assert not hasattr(a,'action') and not hasattr(a,'set_workflow') and not hasattr(a,'ingest')

@pytest.mark.parametrize('variant',['amended','foreign-patient','cross-reference','event','repeated-revision','missing-issued'])
def test_unqualified_initial_report_contract_refused(tmp_path,variant):
    m=api();rows=resources()
    if variant=='amended':rows[1]['status']='amended'
    elif variant=='foreign-patient':rows[1]['subject']={'reference':'Patient/elsewhere'}
    elif variant=='cross-reference':rows[1]['extension']=[{'url':'urn:cross','valueReference':{'reference':'DiagnosticReport/review-001'}}]
    elif variant=='event':rows.append(dict(resourceType='Procedure',id='event',meta={'versionId':'initial'},subject={'reference':'Patient/synthetic-p'},status='completed'))
    elif variant=='repeated-revision':duplicate=copy.deepcopy(rows[1]);duplicate['meta']['versionId']='revision-two';rows.append(duplicate)
    else:rows[1].pop('issued')
    with pytest.raises(ValueError):build(m,tmp_path/'archive',rows)
    assert not (tmp_path/'archive/HEAD').exists()

@pytest.mark.parametrize('kind',['BodyStructure','Specimen','ServiceRequest','Encounter','EpisodeOfCare'])
def test_shared_documentary_identity_across_components_refused(tmp_path,monkeypatch,kind):
    m=api();monkeypatch.setattr(m.planner,'MAX_REPORTS_PER_COMPONENT',1);rows=resources()
    # Existing canonical SourceReference parsing strips terminal sentence period.
    rows[1]['conclusion']+=' '+kind+'/shared.'
    rows[2]['conclusion']+=' '+kind+'/shared; independent administrative note.'
    with pytest.raises(ValueError):build(m,tmp_path/'archive',rows)


def test_documentary_cross_report_pointer_refused(tmp_path):
    m=api();rows=resources();rows[1]['conclusion']+=' DiagnosticReport/review-001.'
    with pytest.raises(ValueError):build(m,tmp_path/'archive',rows)

@pytest.mark.parametrize('reference',['UnknownType/opaque','BodyStructure/*','Encounter/a/b'])
def test_unknown_wildcard_or_malformed_documentary_reference_refused(tmp_path,reference):
    m=api();rows=resources();rows[1]['conclusion']+=' '+reference+'.'
    with pytest.raises(ValueError):build(m,tmp_path/'archive',rows)


def test_offpage_files_are_freshly_verified_for_summary_and_evidence(tmp_path,monkeypatch):
    m=api();monkeypatch.setattr(m.planner,'MAX_REPORTS_PER_COMPONENT',1);root=tmp_path/'archive';build(m,root);a=archive(m,root);page=a.summary(limit=1);item=page['items'][0];directory,info=manifest(root);last=info['components'][-1]['directory'];files=[directory/p for p in info['files'] if p.startswith(last+'/')];assert files
    for file in files:
        original=file.read_bytes();file.write_bytes(original+b'corruption')
        try:
            with pytest.raises(ValueError):a.summary(limit=1)
            with pytest.raises(ValueError):a.summary(cursor=page['next_cursor'],limit=1)
            with pytest.raises(ValueError):a.evidence(item['obligation_id'],snapshot_id=item['latest_snapshot_id'])
        finally:file.write_bytes(original)
        assert a.summary(limit=1)==page


def test_manifest_edit_is_never_trusted(tmp_path):
    m=api();root=tmp_path/'archive';build(m,root);a=archive(m,root);a.summary();directory,info=manifest(root);info['clinical_use_authorized']=True;(directory/'manifest.json').write_text(json.dumps(info))
    with pytest.raises(ValueError):a.summary()


def test_sealed_file_symlink_is_refused_even_for_same_content(tmp_path):
    m=api();root=tmp_path/'archive';build(m,root);directory,info=manifest(root);relative=next(iter(info['files']));file=directory/relative;outside=tmp_path/'same-bytes';outside.write_bytes(file.read_bytes());file.unlink();file.symlink_to(outside)
    with pytest.raises(ValueError):archive(m,root).summary()


def test_cursor_bound_to_current_generation_and_request_limit(tmp_path):
    m=api();root=tmp_path/'archive';head=build(m,root);a=archive(m,root);page=a.summary(limit=1);assert page['next_cursor']
    with pytest.raises(ValueError):a.summary(cursor=page['next_cursor'],limit=2)
    with pytest.raises(ValueError):a.summary(cursor=page['next_cursor']+'x',limit=1)
    build(m,root,resources(3),expected=head)
    with pytest.raises(ValueError):a.summary(cursor=page['next_cursor'],limit=1)


def test_concurrent_initial_publish_has_one_compare_and_swap_winner(tmp_path):
    m=api();root=tmp_path/'archive';barrier=Barrier(2)
    def writer(count):
        barrier.wait(timeout=10)
        try:return ('ok',build(m,root,resources(count)))
        except ValueError:return ('refused',None)
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(writer,[1,2]))
    assert [r[0] for r in results].count('ok')==1 and [r[0] for r in results].count('refused')==1
    assert (root/'HEAD').read_text().strip()==next(r[1] for r in results if r[0]=='ok')
    assert archive(m,root).summary()['total'] in [1,2]


def test_interruption_before_head_replace_preserves_previous_generation(tmp_path,monkeypatch):
    m=api();root=tmp_path/'archive';head=build(m,root);before=archive(m,root).summary();real=os.replace
    def fail_head(src,dst,*args,**kwargs):
        if Path(dst)==root/'HEAD':raise OSError('synthetic publish interruption')
        return real(src,dst,*args,**kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(os,'replace',fail_head)
        with pytest.raises((ValueError,OSError)):build(m,root,resources(3),expected=head)
    assert (root/'HEAD').read_text().strip()==head and archive(m,root).summary()==before


def test_restart_and_uncommitted_directories_do_not_change_visible_pages(tmp_path):
    m=api();root=tmp_path/'archive';(root/'generations'/'uncommitted').mkdir(parents=True);(root/'generations/uncommitted/manifest.json').write_text('{}')
    with pytest.raises(ValueError):archive(m,root).summary()
    head=build(m,root);before=all_items(archive(m,root));stray=root/'generations'/'stray-incomplete';stray.mkdir();(stray/'projection.json').write_text('{bad')
    assert all_items(archive(api(),root))==before
    assert (root/'HEAD').read_text().strip()==head
    with pytest.raises(ValueError):build(m,root,resources(3),expected='not-the-head')
    assert all_items(archive(m,root))==before


def test_wrong_source_or_patient_never_inherits_archive_authority(tmp_path):
    m=api();root=tmp_path/'archive';build(m,root)
    for source,patient in [(SourceIdentity('other-review-source','research'),'synthetic-p'),(SOURCE,'foreign-patient')]:
        with pytest.raises(ValueError):m.Archive(root,source,patient).summary()


def test_invalid_page_limit_grammar_refused(tmp_path):
    m=api();root=tmp_path/'archive';build(m,root);a=archive(m,root)
    for limit in [0,-1,101,True,'1',None]:
        with pytest.raises(ValueError):a.summary(limit=limit)
