"""Bounded offline synthetic attachment accounting; no fetching or clinical authority.

Capture bytes and decoded inline bytes remain immutable. A URL is only an
opaque supplied locator, never content, a patient alias, or source configuration.
Server versions are equality tokens; absent versions remain unknown.
"""
import base64
import binascii
from dataclasses import dataclass
import json
import re

from .source_envelope import SourceEnvelope, canonical, sha
from .source_identity import SourceIdentity, validate_source_scope
from .clinical_identity import PatientIdentity
from .safe_clinical_text import extract_safe_clinical_text
from .source_lifecycle import NEGATIVE, classify_transition

ERROR = 'Attachment evidence requires source reconciliation'
MAX_RESOURCE_BYTES = 20 * 1024 * 1024
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
MAX_ATTACHMENTS = 100


def _require(condition):
    if not condition:
        raise ValueError(ERROR)


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result)
        result[key] = value
    return result


@dataclass(frozen=True, init=False)
class AttachmentManifest:
    """Immutable single captured report with bounded, supplied-only attachments."""
    _raw: bytes
    _manifest: str
    _inline: tuple
    _envelopes: tuple

    @classmethod
    def from_resource(cls, raw, source, *, synthetic_only):
        _require(synthetic_only is True and type(source) is SourceIdentity)
        _require(type(raw) is bytes and 0 < len(raw) <= MAX_RESOURCE_BYTES)
        try:
            resource = json.loads(raw, object_pairs_hook=_unique_pairs,
                                  parse_constant=lambda _: (_ for _ in ()).throw(ValueError(ERROR)))
            _require(type(resource) is dict)
            _require(resource.get('resourceType') in {'DocumentReference', 'DiagnosticReport'})
            _require(isinstance(resource.get('id'), str) and re.fullmatch(r'[A-Za-z0-9.-]{1,64}', resource['id']))
            _require(isinstance(resource.get('status'), str) and bool(resource['status']))
            subject = resource.get('subject', {}).get('reference')
            # No aliases, suffix extraction or attachment-URI identity inference.
            _require(isinstance(subject, str) and re.fullmatch(r'Patient/[A-Za-z0-9.-]{1,64}', subject))
            validate_source_scope(resource, source)
            meta = resource.get('meta', {})
            _require(type(meta) is dict)
            version = meta.get('versionId')
            _require(version is None or isinstance(version, str) and re.fullmatch(r'[A-Za-z0-9.-]{1,64}', version))
            if resource['resourceType'] == 'DocumentReference':
                content = resource.get('content', [])
                _require(type(content) is list and all(type(row) is dict and type(row.get('attachment')) is dict for row in content))
                attachments = [row['attachment'] for row in content]
                path = 'content'
            else:
                attachments = resource.get('presentedForm', [])
                path = 'presentedForm'
            _require(type(attachments) is list and len(attachments) <= MAX_ATTACHMENTS)
            inline, envelopes, rows = {}, {}, []
            total = 0
            for index, attachment in enumerate(attachments):
                _require(type(attachment) is dict)
                url = attachment.get('url')
                _require(url is None or isinstance(url, str) and 0 < len(url) <= 8192)
                mime = attachment.get('contentType')
                _require(mime is None or isinstance(mime, str) and len(mime) <= 256)
                row = {'index': index, 'source_path': f'{path}/{index}',
                       'attachment_url_availability': 'available' if url is not None else 'missing',
                       'url_fetched': False, 'content_type': mime,
                       'content_availability': 'missing', 'content_sha256': None,
                       'byte_length': None, 'envelope_id': None,
                       'text_review_allowed': False, 'extraction_status': 'missing',
                       'source_document_complete': 'unknown'}
                if 'data' in attachment:
                    encoded = attachment['data']
                    try:
                        _require(type(encoded) is str and 0 < len(encoded) <= 4 * ((MAX_ATTACHMENT_BYTES + 2) // 3))
                        data = base64.b64decode(encoded, validate=True)
                        _require(0 < len(data) <= MAX_ATTACHMENT_BYTES)
                    except (ValueError, binascii.Error):
                        row.update(content_availability='refused', extraction_status='inline_refused')
                    else:
                        total += len(data)
                        _require(total <= MAX_RESOURCE_BYTES)
                        inline[index] = data
                        row.update(content_availability='inline_available', content_sha256=sha(data),
                                   byte_length=len(data), extraction_status='unsupported_content_type')
                        base_mime = mime.split(';', 1)[0].strip().lower() if mime else None
                        if base_mime in {'text/html', 'text/rtf', 'application/rtf'}:
                            kind = 'html' if base_mime == 'text/html' else 'rtf'
                            extraction = extract_safe_clinical_text(data, kind)
                            envelope = SourceEnvelope.from_extraction(data, extraction, source, synthetic_only=True,
                                                                      patient=PatientIdentity(source, subject.split("/", 1)[1]))
                            envelopes[index] = envelope
                            row.update(envelope_id=envelope.id,
                                       text_review_allowed=extraction['text_review_allowed'],
                                       extraction_status=extraction['safe_text']['status'])
                rows.append(row)
            manifest = {'schema': 'clinloop.attachment-manifest.v1', 'synthetic_only': True,
                        'source': source.descriptor(), 'subject_reference': subject,
                        'resource_reference': resource['resourceType'] + '/' + resource['id'],
                        'resource_canonical_sha256': sha(canonical(resource).encode()),
                        'original_sha256': sha(raw), 'original_byte_length': len(raw),
                        'server_version': version, 'version_order': 'unknown', 'status': resource['status'],
                        'attachments': rows, 'source_document_complete': 'unknown',
                        'requires_reconciliation': not rows or any(not r['text_review_allowed'] for r in rows),
                        'clinical_use_authorized': False, 'authorizes_closure': False, 'network_calls': 0}
            obj = object.__new__(cls)
            object.__setattr__(obj, '_raw', raw)
            object.__setattr__(obj, '_manifest', canonical(manifest))
            object.__setattr__(obj, '_inline', tuple(inline.items()))
            object.__setattr__(obj, '_envelopes', tuple(envelopes.items()))
            return obj
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError, RecursionError):
            raise ValueError(ERROR) from None

    @property
    def id(self):
        return sha(self._manifest.encode())

    def manifest(self):
        return json.loads(self._manifest)

    def original_bytes(self):
        return self._raw

    def attachment_bytes(self, index):
        _require(type(index) is int and index in dict(self._inline))
        return dict(self._inline)[index]

    def envelope(self, index):
        _require(type(index) is int and 0 <= index < len(self.manifest()['attachments']))
        return dict(self._envelopes).get(index)


def reconcile_attachment_version(previous, current, *, prior_invalidated=False):
    """Classify supplied observations; retain both originals and sticky invalidation.

    The result references immutable manifests owned by the caller. It neither
    replaces source bytes nor clears invalidation nor updates a clinical store.
    """
    _require(type(current) is AttachmentManifest and type(prior_invalidated) is bool)
    _require(previous is None or type(previous) is AttachmentManifest)
    before = previous.manifest() if previous else None
    after = current.manifest()
    if before:
        _require(all(before[k] == after[k] for k in ('source', 'subject_reference', 'resource_reference')))
    old_resource = json.loads(previous.original_bytes()) if previous else None
    transition = classify_transition(old_resource, json.loads(current.original_bytes()))
    # Duplicate equality is not permission to revive negative evidence. Retain
    # an observed prior negative state even when the caller omitted its flag.
    invalidated = (prior_invalidated or transition.invalidates_prior
                   or after['status'] in NEGATIVE
                   or bool(before and before['status'] in NEGATIVE))
    return {'schema': 'clinloop.attachment-reconciliation.v1', 'source': after['source'],
            'previous_manifest_id': previous.id if previous else None, 'current_manifest_id': current.id,
            'state': transition.state, 'invalidates_prior': transition.invalidates_prior,
            'invalidated': invalidated,
            'requires_reconciliation': after['requires_reconciliation'] or invalidated,
            'version_order': 'unknown', 'allows_completion': False,
            'clinical_use_authorized': False, 'authorizes_closure': False}
