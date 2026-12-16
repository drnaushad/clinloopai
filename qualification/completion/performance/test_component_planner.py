"""Frozen preimplementation tests for narrow OFFLINE report-only planning.
This planner does not ingest, page, authorize, or claim connected patient scaling.
"""
from pathlib import Path
import importlib.util
import pytest
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.source_identity import SourceIdentity
SOURCE=SourceIdentity('completion-synthetic','ehr')

def api():
 s=importlib.util.spec_from_file_location('completion_component_planner',Path(__file__).with_name('component_plan.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def resources(count):
 return [{'resourceType':'Patient','id':'p','meta':{'versionId':'1'}}]+[{'resourceType':'DiagnosticReport','id':'r'+str(i),'meta':{'versionId':'1'},'status':'final','subject':{'reference':'Patient/p'},'issued':'2026-11-01T00:00:00Z','conclusion':'Left breast mass A 12 mm. Biopsy of mass A is recommended.'} for i in range(count)]

def test_bounded_deterministic_plan_has_exact_document_membership():
 rows=resources(2500);m=api();p=m.plan(rows,SOURCE,'p')
 assert p==m.plan(list(reversed(rows)),SOURCE,'p')
 assert p['schema']=='clinloop.completion.report-component-plan.v1'
 assert len(p['components'])==100 and p['clinical_use_authorized'] is False and p['authorizes_closure'] is False
 ids=[r['id'] for c in p['components'] for r in c['resources'] if r['resourceType']=='DiagnosticReport']
 assert len(ids)==len(set(ids))==2500
 for component in p['components']:
  assert len(component['resources'])<=26
  CoverageContext.from_fhir({'resourceType':'Bundle','entry':[{'resource':r} for r in component['resources']]},SOURCE)

@pytest.mark.parametrize('field,value',[('basedOn',[{'reference':'ServiceRequest/shared'}]),('extension',[{'url':'urn:cross','valueReference':{'reference':'DiagnosticReport/r1'}}]),('subject',{'reference':'Patient/other'}),('status','amended')])
def test_cross_component_or_unqualified_documentary_semantics_refused(field,value):
 rows=resources(2);rows[1][field]=value
 with pytest.raises(ValueError):api().plan(rows,SOURCE,'p')

def test_duplicate_identity_and_oversized_component_refused():
 rows=resources(2);rows.append(rows[1])
 with pytest.raises(ValueError):api().plan(rows,SOURCE,'p')
 rows=resources(1);rows[1]['conclusion']='s'*2000001
 with pytest.raises(ValueError):api().plan(rows,SOURCE,'p')

def test_original_coverage_source_limits_unchanged():
 for rows in (resources(1000),resources(1)):
  if len(rows)==2:rows[1]['conclusion']='s'*2000001
  with pytest.raises(ValueError):CoverageContext.from_fhir({'resourceType':'Bundle','entry':[{'resource':r} for r in rows]},SOURCE)
