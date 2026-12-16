"""Narrow offline component planner. No persistence, graph union, or serving API.

Only initial final reports without event/cross-document links qualify. Explicit
rejection keeps arbitrary connected FHIR graphs outside this planning contract.
Each component goes through the unchanged legacy CoverageContext bounds.
"""
import json
from src.clinloop_engine.coverage_context import CoverageContext,canonical_json,digest
from src.clinloop_engine.source_identity import SourceIdentity

MAX_REPORTS_PER_COMPONENT=25
MAX_COMPONENTS=100
MAX_AGGREGATE_SOURCE_BYTES=8000000

def require(ok):
 if not ok:raise ValueError('Offline component planning requires reconciliation')

def plan(resources,source,patient):
 require(type(source) is SourceIdentity and isinstance(patient,str) and patient)
 require(isinstance(resources,list) and 1<len(resources)<=1+MAX_REPORTS_PER_COMPONENT*MAX_COMPONENTS)
 raw=canonical_json(resources);require(len(raw.encode())<=MAX_AGGREGATE_SOURCE_BYTES)
 rows=json.loads(raw);patients=[];reports=[];seen=set()
 for r in rows:
  require(isinstance(r,dict) and isinstance(r.get('id'),str))
  key=(r.get('resourceType'),r['id']);require(key not in seen);seen.add(key)
  require(set(r.get('meta',{}))=={'versionId'})
  if r.get('resourceType')=='Patient':
   require(set(r)=={'resourceType','id','meta'} and r['id']==patient);patients.append(r)
  else:
   require(r.get('resourceType')=='DiagnosticReport')
   require(set(r)=={'resourceType','id','meta','status','subject','issued','conclusion'})
   require(r['status']=='final' and r['subject']=={'reference':'Patient/'+patient})
   require(isinstance(r['conclusion'],str) and r['conclusion'] and isinstance(r['issued'],str))
   reports.append(r)
 require(len(patients)==1 and reports)
 components=[];reports.sort(key=lambda r:r['id'])
 for start in range(0,len(reports),MAX_REPORTS_PER_COMPONENT):
  values=patients+reports[start:start+MAX_REPORTS_PER_COMPONENT]
  CoverageContext.from_fhir({'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in values]},source)
  components.append({'digest':digest(canonical_json(values)),'resources':values})
 result={'schema':'clinloop.completion.report-component-plan.v1','source':source.descriptor(),'patient_id':patient,
         'components':components,'clinical_use_authorized':False,'authorizes_closure':False}
 return {**result,'manifest_digest':digest(canonical_json(result))}
