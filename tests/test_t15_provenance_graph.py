"""Frozen independent T15 graph projection acceptance using actual T05-T08."""
from dataclasses import replace
import hashlib
import importlib

import pytest

from t07_cases import make_case, SOURCE, OTHER, AS_OF
from src.clinloop_engine.clinical_identity import PatientIdentity, DocumentIdentity, DocumentRevision, SourceReference, EvidenceSpan
from src.clinloop_engine.document_sources import page_record, summary
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.research_pipeline import analyse_snapshot

ORIGINAL = b'%PDF-synthetic-provenance-packet'


def setup():
    obligation, _, bundle, _ = make_case('only_a')
    revision = obligation.recommendation.revision
    snapshot = analyse_snapshot(bundle, SOURCE, 'p', as_of=AS_OF)
    return revision, snapshot


def envelope(revision, source=SOURCE, patient=None, text=None):
    original_text = revision.original_text if text is None else text
    pages = [page_record(1, original_text, None)]
    data = {'kind': 'pdf', 'pages': pages, 'page_count': 1, 'sha256': hashlib.sha256(ORIGINAL).hexdigest(), **summary(pages)}
    return SourceEnvelope.from_extraction(ORIGINAL, data, source, synthetic_only=True,
                                          patient=revision.patient if patient is None else patient)


def project(*args):
    return importlib.import_module('src.clinloop_engine.document_provenance').project_provenance(*args)


def test_actual_t05_t08_projection_binds_exact_evidence_without_snapshot_mutation():
    revision, snapshot = setup(); before = snapshot.dumps()
    source = envelope(revision); rep = source.manifest()['representations'][0]
    got = project(source, revision, rep['id'], snapshot)
    assert got['schema'] == 'clinloop.research.document-provenance.v1'
    assert got['base_snapshot_id'] == snapshot.to_dict()['snapshot_id']
    assert got['source'] == SOURCE.descriptor() and got['patient'] == revision.patient.id
    assert got['research_only'] is True
    assert got['clinical_use_authorized'] is False and got['authorizes_closure'] is False
    assert got['manifest'] == source.manifest()
    assert len(got['bindings']) == 1
    binding = got['bindings'][0]
    span = EvidenceSpan(revision, 0, len(revision.original_text), revision.original_text)
    assert binding['evidence_span_id'] == span.id
    assert binding['revision_id'] == revision.id
    assert binding['representation_id'] == rep['id']
    assert (binding['start'], binding['end'], binding['quote']) == (0, len(revision.original_text), revision.original_text)
    got['manifest']['representations'].clear()
    assert source.manifest()['representations']
    assert snapshot.dumps() == before
    assert project(source, revision, rep['id'], snapshot)['manifest']['representations']


@pytest.mark.parametrize('defect', ['patient', 'source', 'revision_absent', 'text', 'snapshot_dict', 'representation'])
def test_wrong_source_patient_revision_or_text_cannot_be_attached_by_similarity(defect):
    revision, snapshot = setup(); source = envelope(revision)
    rep = source.manifest()['representations'][0]['id']
    if defect == 'patient':
        patient = PatientIdentity(SOURCE, 'q')
        foreign = DocumentRevision(DocumentIdentity(SourceReference(patient, 'DiagnosticReport/original')), '1', revision.original_text)
        source = envelope(foreign)
    elif defect == 'source':
        patient = PatientIdentity(OTHER, 'p')
        foreign = DocumentRevision(DocumentIdentity(SourceReference(patient, 'DiagnosticReport/original')), '1', revision.original_text)
        source = envelope(foreign, OTHER)
    elif defect == 'revision_absent': revision = replace(revision, version='absent-version')
    elif defect == 'text': source = envelope(revision, text=revision.original_text + ' SYNTHETIC changed')
    elif defect == 'snapshot_dict': snapshot = snapshot.to_dict()
    elif defect == 'representation': rep = 'unknown'
    if defect in {'patient', 'source', 'text'}: rep = source.manifest()['representations'][0]['id']
    with pytest.raises(ValueError): project(source, revision, rep, snapshot)
