"""Convert independent source-authored fixtures to T12/T13 references, never predictions.

Simulated reviewer slots below satisfy the engineering protocol representation.
They do not assert that two humans, clinicians, or authenticated reviewers exist.
Evaluation fixtures must not be used for implementation or prompt tuning.
"""
from pathlib import Path
import hashlib
import json
import sys

R = Path(__file__).resolve().parents[2]
Q = Path(__file__).resolve().parent
sys.path.insert(0, str(R))
from src.clinloop_engine.clinical_identity import (PatientIdentity, SourceReference,
    DocumentIdentity, DocumentRevision)
from src.clinloop_engine.source_identity import SourceIdentity
from src.validation.reference_integrity import digest, freeze_reference

CASES = json.loads((Q / 'reference-packet-independent.json').read_text())['cases']

def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')

def source(c):
    return SourceIdentity(c['source'][0], c['source'][1], ())

def revision(c):
    d = c['documents'][0]
    patient = PatientIdentity(source(c), c['patient'])
    return DocumentRevision(DocumentIdentity(SourceReference(patient,
        'DiagnosticReport/' + d['local_id'])), d['version'], d['text'], d['text_status'])

def item(c, id, label, episode, action='core_needle_biopsy', deadline=None):
    """Prediction formatting helper. No reference lookup or inferred identity."""
    r = revision(c)
    return dict(id=id, rule='continuous-documentary-instance', source=r.patient.namespace,
        patient=r.patient.local_id,
        finding=r.id + ':authored-label:' + label if label is not None else None,
        action=action, episode=episode, milestone='sampling_performed', grounded=True,
        coverage='unresolved', closed=False, deadline=deadline, workflow=None)

def freeze():
    docs, cases = [], []
    for c in CASES:
        r = revision(c)
        assert sum(len(d['text'].encode('utf8')) for d in c['documents']) <= 2500
        instances, evidence = [], {}
        for authored in c['reference_instances']:
            instance = item(c, authored['id'], authored['label'], authored['episode'],
                authored['action'], authored['deadline'])
            instances.append(instance)
            evidence[instance['id']] = [dict(document_id=c['id'], **a) for a in authored['evidence']]
        ref = dict(id=c['id'], patient_group=c['patient'], language=c['language'], instances=instances)
        h = digest(ref)
        docs.append(dict(id=c['id'], site='synthetic-site-' + c['id'],
            source=r.patient.namespace, patient=r.patient.local_id,
            document_group=c['documents'][0]['local_id'], version=r.version,
            text=r.original_text, sha256=hashlib.sha256(r.original_text.encode()).hexdigest(),
            language=c['language'], completeness='complete'))
        cases.append(dict(id=c['id'], partition=c['split'], patient_group=c['patient'],
            template_family=c['template_family'], document_ids=[c['id']], reference=ref,
            evidence=evidence, annotations=[dict(reviewer_id='simulated-engineering-slot-' + str(i),
                origin='synthetic_engineering', reference_sha256=h, independent=True) for i in [1, 2]],
            adjudication=dict(state='resolved_synthetic', reviewer_id='simulated-engineering-resolution',
                reference_sha256=h, rationale='Source-authored engineering expectations only. Reviewer slots and resolution are transparent protocol simulations, not independent human or clinician adjudication. Unsupported target identities remain unresolved eligible instances.')))
    packet = dict(schema_version=1, synthetic_only=True,
        dataset_id='continuous-independent-documentary-20261205', version='1',
        purpose='sealed_simulation', partition_axes=['patient','document','site','template'],
        governance=dict(human_qualification='pending',study_authorization='pending',clinical_use_authorized=False),
        documents=docs,cases=cases)
    manifest = freeze_reference(packet)
    save(Q / 'frozen-reference.json', packet)
    save(Q / 'frozen-manifest.json', manifest)
    return packet, manifest

if __name__ == '__main__':
    freeze()
