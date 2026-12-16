"""Inactive T05 identity/evidence contracts, not clinical decisions.

Trusted source context comes from the caller. Coordinates refer to exact Unicode
code points, not OCR pages, rendered glyphs or normalized text.
"""
from __future__ import annotations
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any, ClassVar, Optional
from .source_identity import SourceIdentity, absolute_identity

SCHEMA = 'clinloop.contract.v1'
_ERROR = 'Invalid or conflicting clinical contract; reconciliation required'
_FHIR_ID = re.compile(r'[A-Za-z0-9.-]{1,64}')
_REFERENCE = re.compile(r'([A-Z][A-Za-z0-9]*)/([A-Za-z0-9.-]{1,64})(?:/_history/([A-Za-z0-9.-]{1,64}))?')
_TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')

class ContractError(ValueError):
    """Generic error without source text, identifiers or patient facts."""

def _require(condition: bool) -> None:
    if not condition:
        raise ContractError(_ERROR)

def _text(value: Any, limit: int = 2000, *, empty: bool = False) -> None:
    _require(isinstance(value, str))
    try:
        size = len(value.encode('utf-8'))
    except UnicodeError:
        raise ContractError(_ERROR) from None
    _require(size <= limit and (empty or bool(value.strip())) and '\x00' not in value)

def _token(value: Any) -> None:
    _require(isinstance(value, str) and _TOKEN.fullmatch(value) is not None)

def _choice(value: Any, choices: set[str]) -> None:
    _require(isinstance(value, str) and value in choices)

def _instant(value: Any) -> datetime:
    _require(isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None)
    return value.astimezone(timezone.utc)

def source_instant(value: str) -> datetime:
    """Require a precise source time before parsing to avoid normalized offsets."""
    _require(isinstance(value, str) and not value.endswith('-00:00') and re.fullmatch(
        r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?'
        r'(?:Z|[+-](?:(?:0\d|1[0-3]):[0-5]\d|14:00))', value, re.ASCII))
    try:
        return _instant(datetime.fromisoformat(value.replace('Z', '+00:00')))
    except (ValueError, OverflowError):
        raise ContractError(_ERROR) from None

def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def _digest(value: str) -> str:
    """Full SHA-256; registry additionally checks unhashed keys and content."""
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

def _identity_value(value: Any) -> Any:
    if isinstance(value, ContractRecord):
        return [type(value).__name__, value._key()]
    if isinstance(value, SourceIdentity):
        return {'namespace': value.key}
    if isinstance(value, datetime):
        return {'instant': _instant(value).isoformat(timespec='microseconds')}
    if isinstance(value, tuple):
        return [_identity_value(v) for v in value]
    _require(value is None or type(value) in (str, int, bool))
    return value

class ContractRecord:
    """Versioned immutable identity. No completion decision or clinical status."""
    schema: ClassVar[str] = SCHEMA
    def _key(self) -> Any:
        return {f.name: _identity_value(getattr(self, f.name)) for f in fields(self) if f.init}
    @property
    def id(self) -> str:
        return type(self).__name__ + '-v1-' + _digest(_json([SCHEMA, type(self).__name__, self._key()]))
    @property
    def authorizes_closure(self) -> bool:
        return False

def _same_patient(patient: PatientIdentity, *values: Any) -> None:
    _require(isinstance(patient, PatientIdentity))
    for value in values:
        if value is not None:
            other = getattr(value, 'patient', None)
            _require(isinstance(other, PatientIdentity) and (other.namespace, other.local_id) == (patient.namespace, patient.local_id))

def _members(value: Any, cls: Any) -> tuple:
    _require(type(value) is tuple and len(value) <= 1000 and all(isinstance(v, cls) for v in value))
    _require(len({v.id for v in value}) == len(value))
    return tuple(sorted(value, key=lambda v: v.id))

def _reasons(value: Any) -> tuple[str, ...]:
    _require(type(value) is tuple and len(value) <= 100)
    for text in value:
        _text(text)
    _require(len(set(value)) == len(value))
    return tuple(sorted(value))

@dataclass(frozen=True)
class PatientIdentity(ContractRecord):
    source: SourceIdentity = field(compare=False, repr=False)
    local_id: str
    namespace: str = field(init=False)
    def __post_init__(self):
        _require(isinstance(self.source, SourceIdentity))
        _require(isinstance(self.local_id, str) and _FHIR_ID.fullmatch(self.local_id) is not None)
        object.__setattr__(self, 'namespace', self.source.key)
    @property
    def patient(self) -> PatientIdentity:
        return self
    def _key(self):
        return {'namespace': self.namespace, 'local_id': self.local_id}

@dataclass(frozen=True)
class SourceReference(ContractRecord):
    patient: PatientIdentity
    reference: str
    def __post_init__(self):
        _require(isinstance(self.patient, PatientIdentity) and isinstance(self.reference, str))
        try:
            absolute = absolute_identity(self.reference)
            if absolute:
                self.patient.source.require_endpoint(absolute[0])
                reference = absolute[1]
            else:
                reference = self.reference
            match = _REFERENCE.fullmatch(reference)
            _require(match is not None)
            _require(match[1] != 'Patient' or match[2] == self.patient.local_id)
        except (ValueError, TypeError, AttributeError):
            raise ContractError(_ERROR) from None
        object.__setattr__(self, 'reference', reference)
    @property
    def logical_reference(self) -> str:
        return self.reference.split('/_history/')[0]
    @property
    def resource_type(self) -> str:
        return self.reference.split('/')[0]
    @property
    def version(self) -> Optional[str]:
        return self.reference.split('/_history/')[1] if '/_history/' in self.reference else None

@dataclass(frozen=True)
class DocumentIdentity(ContractRecord):
    reference: SourceReference
    def __post_init__(self):
        _require(isinstance(self.reference, SourceReference) and self.reference.version is None)
        _require(self.reference.resource_type in {'DiagnosticReport', 'DocumentReference', 'Composition', 'Observation', 'Binary', 'Report'})
    @property
    def patient(self) -> PatientIdentity:
        return self.reference.patient

@dataclass(frozen=True)
class DocumentRevision(ContractRecord):
    document: DocumentIdentity
    version: Optional[str]
    original_text: str = field(repr=False)
    text_status: str = 'unknown'
    def __post_init__(self):
        _require(isinstance(self.document, DocumentIdentity))
        if self.version is not None:
            _require(isinstance(self.version, str) and _FHIR_ID.fullmatch(self.version) is not None)
        _text(self.original_text, 128000)
        _choice(self.text_status, {'complete', 'incomplete', 'unknown'})
    @property
    def patient(self) -> PatientIdentity:
        return self.document.patient
    def _key(self):
        return {'document': _identity_value(self.document), 'version': self.version,
                'text_sha256': hashlib.sha256(self.original_text.encode('utf-8')).hexdigest()}

@dataclass(frozen=True)
class EvidenceSpan(ContractRecord):
    revision: DocumentRevision
    start: int
    end: int
    quote: str = field(repr=False)
    def __post_init__(self):
        _require(isinstance(self.revision, DocumentRevision))
        _require(type(self.start) is int and type(self.end) is int and 0 <= self.start < self.end <= len(self.revision.original_text))
        _text(self.quote, 128000)
        _require(self.quote == self.revision.original_text[self.start:self.end])
    @property
    def patient(self) -> PatientIdentity:
        return self.revision.patient


@dataclass(frozen=True)
class Anatomy(ContractRecord):
    site: Optional[str] = None
    laterality: str = 'unknown'
    conflicts: tuple[str, ...] = ()
    def __post_init__(self):
        if self.site is not None:
            _text(self.site, 256)
        _choice(self.laterality, {'left', 'right', 'bilateral', 'midline', 'not_applicable', 'unknown', 'conflicting'})
        conflicts = _reasons(self.conflicts)
        _require((len(conflicts) >= 2) if self.laterality == 'conflicting' else not conflicts)
        object.__setattr__(self, 'conflicts', conflicts)


@dataclass(frozen=True)
class Measurement(ContractRecord):
    value: str
    unit: str
    evidence: EvidenceSpan
    def __post_init__(self):
        from decimal import Decimal, InvalidOperation
        _require(isinstance(self.evidence, EvidenceSpan))
        _text(self.value, 64)
        _text(self.unit, 64)
        _require(re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', self.value) is not None)
        try:
            value = Decimal(self.value)
            _require(value.is_finite() and abs(value.as_tuple().exponent) <= 128)
            canonical = format(value, 'f')
        except (InvalidOperation, ValueError):
            raise ContractError(_ERROR) from None
        canonical = canonical.rstrip('0').rstrip('.') if '.' in canonical else canonical
        object.__setattr__(self, 'value', '0' if value == 0 else canonical)
    @property
    def patient(self) -> PatientIdentity:
        return self.evidence.patient


@dataclass(frozen=True)
class Cardinality(ContractRecord):
    exact: Optional[int] = None
    minimum: Optional[int] = None
    def __post_init__(self):
        _require(self.exact is None or self.minimum is None)
        for value in (self.exact, self.minimum):
            _require(value is None or (type(value) is int and 0 < value <= 1000000))


@dataclass(frozen=True)
class ReferenceLink(ContractRecord):
    patient: PatientIdentity
    kind: str
    status: str
    references: tuple[SourceReference, ...] = ()
    evidence: Optional[EvidenceSpan] = None
    reason: str = ''
    def __post_init__(self):
        _require(isinstance(self.patient, PatientIdentity))
        _choice(self.kind, {'target', 'specimen', 'episode'})
        _choice(self.status, {'source_asserted', 'unresolved', 'conflicting'})
        refs = _members(self.references, SourceReference)
        _require(self.evidence is None or isinstance(self.evidence, EvidenceSpan))
        _same_patient(self.patient, *refs, self.evidence)
        types = {'target': {'BodyStructure'}, 'specimen': {'Specimen'}, 'episode': {'Encounter', 'EpisodeOfCare'}}
        _require(all(ref.resource_type in types[self.kind] for ref in refs))
        _text(self.reason, empty=True)
        if self.status == 'source_asserted':
            _require(len(refs) == 1 and self.evidence is not None)
        elif self.status == 'conflicting':
            _require(len(refs) >= 2 and self.evidence is not None)
        else:
            _require(bool(self.reason.strip()))
        object.__setattr__(self, 'references', refs)
