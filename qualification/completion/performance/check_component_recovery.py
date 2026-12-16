"""Conditional <=30s read-only timeout inspection; never a benchmark retry."""
from pathlib import Path
import sys,json,time
import component_store as m
from measure_component_store import SOURCE,provenance
from src.clinloop_engine.research_worklist import wire

def inspect(root):
 start=time.perf_counter();root=Path(root)
 result={'schema':'clinloop.completion.component-timeout-inspection-result.v1','read_only':True,'original_benchmark_pass':False,'full_pagination_completed':False,'application_qualification':False,'clinical_use_authorized':False,'head_present':(root/'HEAD').is_file(),'host_provenance':provenance()}
 if result['head_present']:
  archive=m.Archive(root,SOURCE,'p')
  with m.locked(root):generation,directory,manifest=archive._load()
  ids=[r['obligation_id'] for r in manifest['rows']]
  result.update(generation=generation,manifest_and_all_files_integrity_verified=True,manifest_declared_obligations=len(ids),distinct_obligation_ids=len(set(ids)),components=len(manifest['components']),graph_store_publication_scope='Published manifest following build-time actual typed graph/T09 roundtrip; not a new graph evaluation')
  page=archive.summary(limit=100)
  result.update(first_page_completed=True,first_page_items=len(page['items']),first_page_total=page['total'],first_page_wire_bytes=len(wire(page)),first_page_has_next=page['next_cursor'] is not None)
 else:result.update(manifest_and_all_files_integrity_verified=False,first_page_completed=False,graph_store_publication_scope='No committed HEAD; incomplete staging is not publication')
 result['inspection_seconds']=time.perf_counter()-start
 return result

if __name__=='__main__':print(json.dumps(inspect(sys.argv[1]),indent=2))
