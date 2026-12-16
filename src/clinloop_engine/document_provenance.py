"""Read-only T15 source overlay, conditional on actual T05/T08 identity.

No clinical graph mutation, fallback identity mapping or decision computation.
"""
from .source_envelope import SourceEnvelope,require
from .clinical_identity import DocumentRevision
from .research_pipeline import ResearchSnapshot
from .research_graph import value,validate_graph
from dataclasses import fields


def project_provenance(envelope,revision,representation_id,snapshot):
    require(type(envelope) is SourceEnvelope and type(revision) is DocumentRevision and type(snapshot) is ResearchSnapshot)
    data=snapshot.to_dict();validate_graph(data)
    manifest=envelope.manifest()
    require(manifest['source']==revision.patient.source.descriptor() and revision.patient.namespace==data['source_namespace'] and manifest['patient']==data['patient_identity'])
    nodes=data['graph']['nodes']
    expected={f.name:value(getattr(revision,f.name)) for f in fields(revision) if f.init}
    require(any(n['id']==revision.id and n['kind']=='DocumentRevision' and n['data']==expected for n in nodes))
    span=envelope.as_evidence(revision,representation_id,0,len(revision.original_text))
    return {'schema':'clinloop.research.document-provenance.v1','base_snapshot_id':data['snapshot_id'],
        'source':manifest['source'],'patient':manifest['patient'],'research_only':True,
        'clinical_use_authorized':False,'authorizes_closure':False,'manifest':manifest,
        'envelope_id':envelope.id,'bindings':[{'evidence_span_id':span.id,'representation_id':representation_id,
            'revision_id':revision.id,'start':span.start,'end':span.end,'quote':span.quote}]}
