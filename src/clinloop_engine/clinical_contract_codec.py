"""Bounded codec and atomic in-memory collision registry for inactive T05 data.

No DB, filesystem, model, network, clinical matching or approval side effects.
Only the explicit static contract allowlist can be reconstructed.
"""
from dataclasses import fields
from datetime import datetime
from . import clinical_identity as ci
from .model_json import strict_object

# T05 references that assert a single patient's clinical context. Unknown
# resource kinds are not presumed patient-owned (e.g. Organization). This is
# consistency of supplied claims, not a source lookup or ownership proof.
_PATIENT_OWNED = frozenset({'Patient', 'DiagnosticReport', 'DocumentReference',
    'Composition', 'Observation', 'Binary', 'Report', 'BodyStructure', 'Specimen',
    'Encounter', 'EpisodeOfCare', 'Procedure', 'Task', 'Communication'})


def _types():
    from .obligation_instances import (FindingMention, TargetGroup, CoverageRequirement,
        Deadline, ObligationInstance, CompletionEvidence, LegacyObligation, IdentityRelation)
    classes = (ci.PatientIdentity, ci.SourceReference, ci.DocumentIdentity, ci.DocumentRevision,
               ci.EvidenceSpan, ci.Anatomy, ci.Measurement, ci.Cardinality, ci.ReferenceLink,
               FindingMention, TargetGroup, CoverageRequirement, Deadline, ObligationInstance,
               CompletionEvidence, LegacyObligation, IdentityRelation)
    return {cls.__name__: cls for cls in classes}


def _encode(value, depth=0):
    ci._require(depth <= 32)
    if isinstance(value, ci.SourceIdentity):
        return {'source_namespace': value.key}
    if isinstance(value, datetime):
        return {'instant': ci._instant(value).isoformat(timespec='microseconds')}
    if isinstance(value, ci.ContractRecord):
        ci._require(type(value).__name__ in _types() and _types()[type(value).__name__] is type(value))
        return {'type': type(value).__name__, 'id': value.id,
                'fields': {f.name: _encode(getattr(value, f.name), depth+1) for f in fields(value) if f.init}}
    if type(value) is tuple:
        return [_encode(v, depth+1) for v in value]
    ci._require(value is None or type(value) in (str, int, bool))
    return value


class ContractRegistry:
    """Idempotent, atomic conflict detection. This is not persistent storage.

    Different content at one stable mention/obligation ID is never last-write
    wins. A conflicting declared source version likewise needs reconciliation.
    """
    def __init__(self):
        self._records = {}
        self._claims = {}
        self._versions = {}
        self._namespace = None
        self._owners = {}

    @property
    def records(self):
        return tuple(self._records[key] for key in sorted(self._records))

    def add(self, record):
        records, claims, versions = self._records.copy(), self._claims.copy(), self._versions.copy()
        owners = self._owners.copy()
        budget = [10000]
        namespaces = {self._namespace} if self._namespace is not None else set()
        def visit(node, depth=0):
            ci._require(depth <= 32 and budget[0] > 0)
            budget[0] -= 1
            if type(node) is tuple:
                for item in node:
                    visit(item, depth+1)
            elif isinstance(node, ci.ContractRecord):
                if isinstance(node, ci.PatientIdentity):
                    namespaces.add(node.namespace)
                    ci._require(len(namespaces) == 1)
                if isinstance(node, ci.SourceReference) and node.resource_type in _PATIENT_OWNED:
                    logical_key = (node.patient.namespace, node.logical_reference)
                    ci._require(logical_key not in owners or owners[logical_key] == node.patient.local_id)
                    owners[logical_key] = node.patient.local_id
                content = ci._json(_encode(node))
                # Compare the unhashed identity key AND full content; hashes do
                # not get to silently assert equivalence after a collision.
                claim = (type(node).__name__, ci._json(node._key()), content)
                ci._require(node.id not in claims or claims[node.id] == claim)
                if isinstance(node, ci.DocumentRevision) and node.version is not None:
                    key = ci._json([node.document._key(), node.version])
                    ci._require(key not in versions or versions[key] == node.original_text)
                    versions[key] = node.original_text
                for f in fields(node):
                    if f.init:
                        visit(getattr(node, f.name), depth+1)
                claims[node.id] = claim
                records[node.id] = node
        ci._require(type(record).__name__ in _types() and type(record) is _types()[type(record).__name__])
        visit(record)
        self._records, self._claims, self._versions = records, claims, versions
        self._namespace = next(iter(namespaces)) if namespaces else None
        self._owners = owners
        return records[record.id]


def dumps(records):
    """Canonical, versioned artifact; never a clinical authorization envelope."""
    ci._require(type(records) is tuple and len(records) <= 1000)
    registry = ContractRegistry()
    roots = {}
    for record in records:
        registry.add(record)
        roots[record.id] = record
    result = ci._json({'schema': ci.SCHEMA, 'clinical_use_authorized': False,
                      'records': [_encode(roots[key]) for key in sorted(roots)]})
    ci._require(len(result.encode('utf-8')) <= 512000)
    return result


def loads(payload, source):
    """Trust only out-of-band source configuration, never a payload identity."""
    ci._require(isinstance(source, ci.SourceIdentity))
    try:
        envelope = strict_object(payload)
        ci._require(set(envelope) == {'schema', 'clinical_use_authorized', 'records'})
        ci._require(envelope['schema'] == ci.SCHEMA and envelope['clinical_use_authorized'] is False)
        ci._require(type(envelope['records']) is list and len(envelope['records']) <= 1000)
        budget = [10000]
        def decode(value, depth=0):
            ci._require(depth <= 32 and budget[0] > 0)
            budget[0] -= 1
            if type(value) is list:
                return tuple(decode(v, depth+1) for v in value)
            if type(value) is not dict:
                ci._require(value is None or type(value) in (str, int, bool))
                return value
            if set(value) == {'source_namespace'}:
                ci._require(value['source_namespace'] == source.key)
                return source
            if set(value) == {'instant'}:
                ci._require(isinstance(value['instant'], str))
                return ci._instant(datetime.fromisoformat(value['instant']))
            ci._require(set(value) == {'type', 'id', 'fields'} and isinstance(value['type'], str))
            cls = _types().get(value['type'])
            ci._require(cls is not None and type(value['fields']) is dict)
            ci._require(set(value['fields']) == {f.name for f in fields(cls) if f.init})
            record = cls(**{k: decode(v, depth+1) for k, v in value['fields'].items()})
            ci._require(record.id == value['id'])
            return record
        records = tuple(decode(value) for value in envelope['records'])
        registry = ContractRegistry()
        for record in records:
            registry.add(record)
        return tuple({record.id: record for record in sorted(records, key=lambda x: x.id)}.values())
    except (ValueError, TypeError, AttributeError, KeyError, RecursionError, OverflowError):
        raise ci.ContractError(ci._ERROR) from None
