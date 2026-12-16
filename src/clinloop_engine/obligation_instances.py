"""Inactive T05 finding/obligation contracts. No extraction, closure or migration.

Mention anchors identify text assertions, not biological lesions. Explicit links
are source assertions pending reconciliation, never permission to close a loop.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from .clinical_identity import (
    ContractRecord, PatientIdentity, SourceReference, DocumentRevision, EvidenceSpan,
    Anatomy, Measurement, Cardinality, ReferenceLink, _require, _text, _token,
    _choice, _instant, _identity_value, _same_patient, _members, _reasons, _json,
)


def _same_revision(revision: DocumentRevision, *evidence: Optional[EvidenceSpan]) -> None:
    for item in evidence:
        if item is not None:
            _require(isinstance(item, EvidenceSpan) and _json(item.revision._key()) == _json(revision._key()))


@dataclass(frozen=True)
class FindingMention(ContractRecord):
    evidence: EvidenceSpan
    anatomy: Anatomy
    cardinality: Cardinality
    assertion: str = 'unknown'
    uncertainty: tuple[str, ...] = ()
    measurements: tuple[Measurement, ...] = ()
    links: tuple[ReferenceLink, ...] = ()
    derived_text: Optional[str] = None
    interpretation_version: str = 'manual.v1'
    def __post_init__(self):
        _require(isinstance(self.evidence, EvidenceSpan) and isinstance(self.anatomy, Anatomy) and isinstance(self.cardinality, Cardinality))
        _choice(self.assertion, {'present', 'absent', 'uncertain', 'conditional', 'historical', 'unknown', 'conflicting'})
        reasons = _reasons(self.uncertainty)
        _require(bool(reasons) or self.assertion not in {'uncertain', 'conflicting'})
        measurements, links = _members(self.measurements, Measurement), _members(self.links, ReferenceLink)
        _same_patient(self.patient, *measurements, *links)
        _same_revision(self.evidence.revision, *(m.evidence for m in measurements), *(link.evidence for link in links))
        if self.derived_text is not None:
            _text(self.derived_text, 128000, empty=True)
        _token(self.interpretation_version)
        object.__setattr__(self, 'uncertainty', reasons)
        object.__setattr__(self, 'measurements', measurements)
        object.__setattr__(self, 'links', links)
    @property
    def patient(self) -> PatientIdentity:
        return self.evidence.patient
    def _key(self):
        return {'anchor': _identity_value(self.evidence), 'interpretation_version': self.interpretation_version}


@dataclass(frozen=True)
class TargetGroup(ContractRecord):
    evidence: EvidenceSpan
    cardinality: Cardinality
    members: tuple[FindingMention, ...] = ()
    assignment: str = 'unresolved'
    interpretation_version: str = 'manual.v1'
    def __post_init__(self):
        _require(isinstance(self.evidence, EvidenceSpan) and isinstance(self.cardinality, Cardinality))
        _choice(self.assignment, {'explicit', 'unresolved'})
        members = _members(self.members, FindingMention)
        # A new interpretation of one source span is not a second target.
        _require(len({_json(member.evidence._key()) for member in members}) == len(members))
        _same_patient(self.patient, *members)
        _same_revision(self.evidence.revision, *(member.evidence for member in members))
        _require(all(member.cardinality.exact == 1 for member in members))
        if self.cardinality.exact is not None:
            _require(len(members) <= self.cardinality.exact)
        if self.assignment == 'explicit':
            _require(self.cardinality.exact is not None and len(members) == self.cardinality.exact)
        _token(self.interpretation_version)
        object.__setattr__(self, 'members', members)
    @property
    def patient(self) -> PatientIdentity:
        return self.evidence.patient
    def _key(self):
        return {'anchor': _identity_value(self.evidence), 'interpretation_version': self.interpretation_version}


@dataclass(frozen=True)
class CoverageRequirement(ContractRecord):
    scope: FindingMention | TargetGroup
    mode: str
    def __post_init__(self):
        _require(isinstance(self.scope, (FindingMention, TargetGroup)))
        _choice(self.mode, {'all_explicit', 'unresolved_group'})
        explicit = (isinstance(self.scope, FindingMention) and self.scope.cardinality.exact == 1
                    or isinstance(self.scope, TargetGroup) and self.scope.assignment == 'explicit')
        _require(explicit if self.mode == 'all_explicit' else not explicit)
    @property
    def patient(self) -> PatientIdentity:
        return self.scope.patient
    @property
    def required_mentions(self) -> tuple[FindingMention, ...]:
        if self.mode != 'all_explicit':
            return ()
        return (self.scope,) if isinstance(self.scope, FindingMention) else self.scope.members


@dataclass(frozen=True)
class Deadline(ContractRecord):
    due_at: Optional[datetime]
    basis: str
    evidence: Optional[EvidenceSpan]
    policy_ref: Optional[str] = None
    reason: str = ''
    def __post_init__(self):
        _choice(self.basis, {'source_recommendation', 'rule_policy', 'unresolved'})
        _require(self.evidence is None or isinstance(self.evidence, EvidenceSpan))
        _text(self.reason, empty=True)
        if self.policy_ref is not None:
            _token(self.policy_ref)
        if self.basis == 'unresolved':
            _require(self.due_at is None and self.policy_ref is None and bool(self.reason.strip()))
        else:
            _require(self.evidence is not None)
            object.__setattr__(self, 'due_at', _instant(self.due_at))
            _require(self.policy_ref is not None if self.basis == 'rule_policy' else self.policy_ref is None)
    @property
    def patient(self) -> Optional[PatientIdentity]:
        return self.evidence.patient if self.evidence else None


@dataclass(frozen=True)
class ObligationInstance(ContractRecord):
    coverage: CoverageRequirement
    rule_id: str
    rule_version: str
    action: str
    milestone: str
    recommendation: EvidenceSpan
    episode: ReferenceLink
    deadline: Deadline
    uncertainty: tuple[str, ...] = ()
    def __post_init__(self):
        _require(isinstance(self.coverage, CoverageRequirement) and isinstance(self.recommendation, EvidenceSpan))
        _require(isinstance(self.episode, ReferenceLink) and self.episode.kind == 'episode' and isinstance(self.deadline, Deadline))
        for code in (self.rule_id, self.rule_version, self.action, self.milestone):
            _token(code)
        _same_patient(self.patient, self.recommendation, self.episode, self.deadline.evidence)
        _same_revision(self.recommendation.revision, self.coverage.scope.evidence, self.episode.evidence, self.deadline.evidence)
        object.__setattr__(self, 'uncertainty', _reasons(self.uncertainty))
    @property
    def patient(self) -> PatientIdentity:
        return self.coverage.patient
    def _key(self):
        return {name: _identity_value(getattr(self, name)) for name in
                ('coverage', 'rule_id', 'rule_version', 'action', 'milestone', 'recommendation', 'episode')}


@dataclass(frozen=True)
class CompletionEvidence(ContractRecord):
    reference: SourceReference
    evidence: EvidenceSpan
    milestone: str
    asserted_targets: tuple[FindingMention, ...] = ()
    def __post_init__(self):
        _require(isinstance(self.reference, SourceReference) and isinstance(self.evidence, EvidenceSpan))
        _require(self.reference.resource_type in {'Procedure', 'Observation', 'DiagnosticReport', 'Task', 'Communication', 'Encounter'})
        _token(self.milestone)
        targets = _members(self.asserted_targets, FindingMention)
        _same_patient(self.patient, self.evidence, *targets)
        object.__setattr__(self, 'asserted_targets', targets)
    @property
    def patient(self) -> PatientIdentity:
        return self.reference.patient


@dataclass(frozen=True)
class LegacyObligation(ContractRecord):
    patient: PatientIdentity
    original_key: str
    rule_id: str
    historical_status: str
    trigger_reference: Optional[SourceReference] = None
    def __post_init__(self):
        _require(isinstance(self.patient, PatientIdentity))
        _text(self.original_key, 512)
        _token(self.rule_id)
        _text(self.historical_status, 128)
        _require(self.trigger_reference is None or isinstance(self.trigger_reference, SourceReference))
        _same_patient(self.patient, self.trigger_reference)
    @property
    def resolution(self) -> str:
        return 'unresolved_legacy_scope'
    def _key(self):
        return {name: _identity_value(getattr(self, name)) for name in ('patient', 'original_key', 'rule_id')}


@dataclass(frozen=True)
class IdentityRelation(ContractRecord):
    left: ContractRecord
    right: ContractRecord
    kind: str
    status: str
    evidence: EvidenceSpan
    reason: str
    def __post_init__(self):
        _choice(self.kind, {'supersedes', 'biological_equivalence_assertion'})
        _choice(self.status, {'source_asserted', 'unresolved', 'conflicting'})
        _require(type(self.left) is type(self.right) and isinstance(self.evidence, EvidenceSpan))
        supported = (DocumentRevision, FindingMention, TargetGroup, ObligationInstance) if self.kind == 'supersedes' else (FindingMention, SourceReference)
        _require(type(self.left) in supported and self.left.id != self.right.id)
        if isinstance(self.left, SourceReference):
            _require(self.left.resource_type == self.right.resource_type == 'BodyStructure')
        _same_patient(self.patient, self.right, self.evidence)
        _text(self.reason)
    @property
    def patient(self) -> PatientIdentity:
        return self.left.patient

# Explicit data-only API; the codec's static allowlist is resolved after import.
from .clinical_contract_codec import ContractRegistry, dumps, loads
