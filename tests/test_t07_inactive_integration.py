"""Synthetic FHIR extraction/matching beside the unchanged active detector."""
import importlib.util
from pathlib import Path
from datetime import datetime
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.breast_fhir import extract_fhir
from src.clinloop_engine.fhir_ingest import bundle_to_events
from src.clinloop_engine.loop_detector import hospital_detector

spec=importlib.util.spec_from_file_location('t07_integration_cases',Path(__file__).with_name('t07_cases.py'));s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)


def test_t06_source_adapter_and_t07_matcher_share_the_exact_original_evidence():
    o,c,b,labels=s.make_case();extraction=extract_fhir(b,s.SOURCE,'p')
    same=[r for r in extraction.reports if r.revision.document.reference.reference=='DiagnosticReport/original'][0]
    assert same.revision.id==o.recommendation.revision.id
    r=match_obligation(same.obligations[0],c,CoverageContext.from_fhir(b,s.SOURCE),as_of=s.AS_OF)
    assert r.status=='supported' and not r.authorizes_closure


def test_active_fhir_to_detector_containment_remains_authoritative_beside_research_matching():
    report='Left breast mass A 12 mm, BI-RADS 4. Left breast mass B 8 mm, BI-RADS 4. Biopsy of both masses is recommended.'
    rows=[{'resourceType':'Patient','id':'p'},{'resourceType':'DiagnosticReport','id':'report','meta':{'versionId':'1'},'status':'final','subject':s.ref('Patient/p'),'effectiveDateTime':'2026-11-01T00:00:00Z','issued':'2026-11-01T00:00:00Z','category':[{'coding':[{'code':'RAD'}]}],'code':{'text':'Mammography'},'conclusion':report},{'resourceType':'Procedure','id':'biopsy','meta':{'versionId':'1'},'status':'completed','subject':s.ref('Patient/p'),'performedDateTime':'2026-11-10T00:00:00Z','code':{'text':'left breast core needle biopsy'},'bodySite':[{'text':'left breast'}]}]
    b={'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in rows]};now=datetime(2026,12,2)
    events,warnings=bundle_to_events(b,evaluation_time=now,source_identity=s.SOURCE)
    detections=hospital_detector(now).process_patient('synthetic-t07','p',events['p'])
    r018=[d for d in detections if d.rule_id=='R018'];assert r018 and all(d.loop_status in {'open','needs_human_review'} for d in r018)
    extracted=extract_fhir(b,s.SOURCE,'p').reports[0]
    assessment=match_obligation(extracted.obligations[0],(),CoverageContext.from_fhir(b,s.SOURCE),as_of=s.AS_OF)
    assert assessment.status in {'unresolved','unsupported'} and not assessment.authorizes_closure
    assert datetime.fromisoformat(r018[0].deadline)==datetime(2026,12,1)
