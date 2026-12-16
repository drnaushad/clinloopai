from pathlib import Path
import importlib.util,sys,tempfile,json,time,statistics,resource
from fastapi.testclient import TestClient
C=Path(__file__).resolve().parent.parent;R=C/'clinloopai-phase1b-t19b-20261204';E=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
spec=importlib.util.spec_from_file_location('measure_fixture',R/'tests/test_t19b_independent.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
with tempfile.TemporaryDirectory(prefix='t19b-measure-') as d:
 g=t.env.__wrapped__(Path(d));e=next(g);t.permit(e,['ingest']);t.permit(e,['evidence','model'],who='alice',role='clinician',id='reader');times=[];sizes=[]
 with TestClient(t.app_for(e)) as c:
  for i in range(10):
   start=time.perf_counter();r=c.post(t.endpoint(e,'document-upload'),json=t.upload_body('Synthetic bilingual Ω 합성 '+str(i)),headers=t.auth(e));times.append((time.perf_counter()-start)*1000);assert r.status_code==200;sizes.append(len(r.content));doc=r.json()['document_id']
   r=c.get(t.endpoint(e,'model-context'),params={'document_id':doc},headers=t.auth(e,'alice'));assert r.status_code==200 and r.json()['inference_executed'] is False
  start=time.perf_counter();r=c.post(t.endpoint(e,'fhir-ingest'),json=t.fhir_body(e),headers=t.auth(e));fhir_ms=(time.perf_counter()-start)*1000;assert r.status_code==200
 result={'synthetic_only':True,'actual_uploads':10,'actual_context_preparations':10,'model_inferences':0,'upload_ms':{'median':statistics.median(times),'min':min(times),'max':max(times)},'upload_wire_bytes':{'min':min(sizes),'max':max(sizes)},'actual_fhir_ingest_ms':fhir_ms,'sqlite_wal_bytes':sum(p.stat().st_size for p in Path(d).glob('policy.db*')),'source_blob_rows':e['research']._db.execute('SELECT count(*) FROM t19b_blobs').fetchone()[0],'source_journal_rows':e['research']._db.execute('SELECT count(*) FROM t19b_journal').fetchone()[0],'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'clinical_use_authorized':False,'limitations':['Single patient, bounded copied synthetic store; no hospital SLA or load qualification','No model inference, hospital transport or external side effects']}
 try:next(g)
 except StopIteration:pass
(E/'bounded-source-performance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
