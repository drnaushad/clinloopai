"""Frozen independent integration reference serializer; contains no reference texts.

Read evaluation input only after candidate code freeze. No predictions or inference.
"""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity
Q=Path(__file__).resolve().parent

def source(c):
    return SourceIdentity(c['source'][0],c['source'][1],())

def revision(c):
    d=c['documents'][0]
    p=PatientIdentity(source(c),c['patient'])
    return DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/'+d['local_id'])),d['version'],d['text'],d['text_status'])

def item(c,id,label,episode,action='core_needle_biopsy',deadline=None):
    r=revision(c)
    return dict(id=id,rule='continuous-documentary-instance',source=r.patient.namespace,patient=r.patient.local_id,
        finding=r.id+':authored-label:'+label if label is not None else None,
        action=action,episode=episode,milestone='sampling_performed',grounded=True,
        coverage='unresolved',closed=False,deadline=deadline,workflow=None)

def load_frozen():
    return (json.loads((Q/'frozen-reference.json').read_text()),json.loads((Q/'frozen-manifest.json').read_text()))
