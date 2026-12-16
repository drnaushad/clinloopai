"""Actual T05/T07/T08 typed roundtrip; no clinical graph activation."""
import hashlib
from t07_cases import make_case,SOURCE,AS_OF
from src.clinloop_engine.document_sources import page_record,summary
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.long_document import process_document
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.breast_fhir import FHIRExtraction
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.research_graph import _project,validate_graph


def test_actual_t16_instances_project_through_existing_t07_t08_without_completion():
    obligation,_,bundle,_=make_case('only_a');revision=obligation.recommendation.revision
    pages=[page_record(1,revision.original_text,None)];raw=b'%PDF-SYNTHETIC-T16-graph'
    data={'kind':'pdf','pages':pages,'page_count':1,'sha256':hashlib.sha256(raw).hexdigest(),**summary(pages)}
    envelope=SourceEnvelope.from_extraction(raw,data,SOURCE,synthetic_only=True,patient=revision.patient)
    result=process_document(envelope,revision)
    context=CoverageContext.from_fhir(bundle,SOURCE)
    extraction=FHIRExtraction((result.extraction,),(),('t16_research_only',),tuple(context.original_resources))
    assessments=tuple(match_obligation(o,(),context,as_of=AS_OF) for o in result.extraction.obligations)
    graph=_project(extraction,context,revision.patient,assessments,as_of=AS_OF)
    validate_graph(graph)
    assert {r['obligation_id'] for r in graph['detector']['rows']}=={o.id for o in result.extraction.obligations}
    assert graph['authorizes_closure'] is False and graph['clinical_use_authorized'] is False
    assert all(r['status']!='supported' for r in graph['detector']['rows'])
