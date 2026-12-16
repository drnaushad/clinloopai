"""Actual T05/T07/T11 contract projection, independent of extraction scoring."""
from dataclasses import replace,asdict
import importlib
import pytest
from src.clinloop_engine.clinical_identity import ReferenceLink,SourceReference
from src.clinloop_engine.breast_extraction import extract_report
from test_t11_independent import positive
from test_t11_store_independent import AS_OF
from t07_cases import make_case,SOURCE
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.coverage_context import CoverageContext


def bridge():return importlib.import_module('src.validation.instance_accuracy').from_obligation


def test_t11_unresolved_target_episode_never_becomes_verified_match():
    api=importlib.import_module('src.clinloop_engine.research_second_reader')
    o=positive(api)['items'][0]['obligation']
    row=bridge()(o)
    assert row['finding'] is None and row['episode'] is None
    assert row['coverage']=='unresolved' and row['closed'] is False
    assert row['recommendation']==o.recommendation.id
    assert row['rule_version']==o.rule_version


def test_actual_T05_T07_coverage_and_qualifiers_roundtrip_without_closure():
    o,candidates,bundle,_=make_case('one_procedure_both');source=SOURCE
    # Source assertions remain unverified by default. Explicit verification is a
    # synthetic evaluation-packet declaration, not hospital authentication.
    episode=ReferenceLink(o.patient,'episode','source_asserted',(SourceReference(o.patient,'Encounter/e0'),),o.recommendation)
    o=replace(o,episode=episode)
    context=CoverageContext.from_fhir(bundle,source)
    assessment=match_obligation(o,candidates,context,as_of=AS_OF)
    row=bridge()(o,assessment,verified_links=True,workflow='new')
    assert row['id']==o.id and row['patient']==o.patient.id and row['source']==o.patient.namespace
    assert row['finding']==o.coverage.id and row['episode']==episode.references[0].id
    assert row['coverage']==assessment.status and row['workflow']=='new' and row['closed'] is False
    assert row['recommendation']==o.recommendation.id and row['rule_version']==o.rule_version
    assert bridge()(o,assessment)['episode'] is None


def test_foreign_assessment_cannot_override_typed_obligation():
    o,candidates,bundle,_=make_case('one_procedure_both');source=SOURCE
    assessment=match_obligation(o,candidates,CoverageContext.from_fhir(bundle,source),as_of=AS_OF)
    with pytest.raises(ValueError):bridge()(replace(o,action='different'),assessment)
    with pytest.raises(ValueError):bridge()(asdict(o))
