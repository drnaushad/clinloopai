"""Single narrow no-limit-change reproduction of actual app refusal guards."""
from pathlib import Path
import sys,json,time,traceback,resource
R=Path(__file__).resolve().parents[3];sys.path[:0]=[str(R),str(R/'tests')]
from t07_cases import SOURCE,AS_OF
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.instance_migration import migrate_copy
import src.clinloop_engine.instance_store as stores
from src.clinloop_engine.source_lifecycle import reconcile_sources
from src.clinloop_engine.coverage_context import canonical_json
n=int(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(parents=True,exist_ok=True);s0=LoopStore(str(d/'legacy.db'),source_identity=SOURCE);s0._db.close();migrate_copy(d/'legacy.db',d/'copy.db',SOURCE);s=stores.ResearchInstanceStore(str(d/'copy.db'),SOURCE)
text=' '.join(f'Left breast mass {l} {i+7} mm. Core biopsy of mass {l} recommended; Encounter/e.' for i,l in enumerate('ABCD'))
rows=[dict(resourceType='Patient',id='p',meta={'versionId':'v1'})]+[dict(resourceType='DiagnosticReport',id='r'+str(i),meta={'versionId':'v1'},status='final',subject={'reference':'Patient/p'},issued='2026-11-01T00:00:00Z',conclusion=text) for i in range(n//4)]
result={'requested_obligations':n,'source_resources':len(rows),'source_canonical_resource_bytes':sum(len(canonical_json(r).encode()) for r in rows),'source_resource_limit':1000,'source_byte_limit':2000000,'typed_byte_limit':20000000};original=stores._validate_typed_data
def measured(data):
 result['actual_typed_bytes']=len(canonical_json(data).encode());result['actual_rows']=len(data['detector']['rows']);return original(data)
stores._validate_typed_data=measured;start=time.perf_counter()
try:reconcile_sources(s,rows,expected_heads={'p':None},as_of=AS_OF,complete=True,extraction_profile='s04');raise AssertionError('expected unchanged refusal')
except ValueError as error:
 result.update(refusal_type=type(error).__name__,traceback=traceback.format_exc(),seconds=time.perf_counter()-start,head_after=s.head('p'),instances=s._db.execute('SELECT count(*) FROM t09_instances').fetchone()[0]);assert result['head_after'] is None and result['instances']==0
finally:s.close()
print(json.dumps(result,indent=2))
