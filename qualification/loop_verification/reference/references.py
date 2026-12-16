"""Text-free reference serialization helpers. Evaluation input stays separately sealed."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity

def source(c):return SourceIdentity(*c['source'],())
def revision(c):
    d=c['documents'][0];p=PatientIdentity(source(c),c['patient'])
    return DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/'+d['local_id'])),d['version'],d['text'],d['text_status'])
def item(c,id,label,episode,action,deadline=None):
    r=revision(c)
    return dict(id=id,rule='continuous-documentary-instance',source=r.patient.namespace,patient=r.patient.local_id,
        finding=r.id+':authored-label:'+label if label is not None else None,action=action,episode=episode,milestone='sampling_performed',grounded=True,coverage='unresolved',closed=False,deadline=deadline,workflow=None)
