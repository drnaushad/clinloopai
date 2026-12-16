"""Frozen synthetic contracts; URI presence never supplies attachment bytes."""
import base64
import copy
import hashlib
import json
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.attachment_reconciliation import AttachmentManifest, reconcile_attachment_version

SOURCE = SourceIdentity('synthetic', 'epic')


def resource(*, data=None, url=None, version=None, status='current', patient='Patient/synthetic'):
    attachment = {'contentType': 'text/html'}
    if data is not None:
        attachment['data'] = base64.b64encode(data).decode()
    if url is not None:
        attachment['url'] = url
    value = {'resourceType': 'DocumentReference', 'id': 'synthetic-report', 'status': status,
             'subject': {'reference': patient}, 'content': [{'attachment': attachment}]}
    if version is not None:
        value['meta'] = {'versionId': version}
    return value


def manifest(value, source=SOURCE):
    return AttachmentManifest.from_resource(json.dumps(value, indent=2).encode(), source,
                                            synthetic_only=True)


def test_exact_bytes_and_safe_envelope_are_retained_without_mutable_aliases():
    inline = '<div>SYNTHETIC 결절 &amp; review</div>'.encode()
    raw = json.dumps(resource(data=inline), indent=2).encode()
    result = AttachmentManifest.from_resource(raw, SOURCE, synthetic_only=True)
    assert result.original_bytes() == raw
    row = result.manifest()['attachments'][0]
    assert result.attachment_bytes(0) == inline
    env = result.envelope(0)
    assert env.original_bytes() == inline
    assert row['envelope_id'] == env.id
    assert row['content_sha256'] == hashlib.sha256(inline).hexdigest()
    assert result.manifest()['source'] == SOURCE.descriptor()
    assert result.manifest()['server_version'] is None
    assert result.manifest()['source_document_complete'] == 'unknown'
    changed = result.manifest(); changed['attachments'].clear()
    assert len(result.manifest()['attachments']) == 1
    assert result.manifest()['authorizes_closure'] is False


@pytest.mark.parametrize('url,availability', [(None, 'missing'), ('Binary/synthetic', 'available')])
def test_missing_inline_is_blocked_even_with_a_url(url, availability):
    result = manifest(resource(url=url))
    row = result.manifest()['attachments'][0]
    assert row['attachment_url_availability'] == availability
    assert row['content_availability'] == 'missing'
    assert row['text_review_allowed'] is False
    assert result.manifest()['requires_reconciliation'] is True
    assert result.envelope(0) is None
    with pytest.raises(ValueError):
        result.attachment_bytes(0)


@pytest.mark.parametrize('raw,mime', [(b'<script>SYNTHETIC</script>', 'text/html'),
                                    (b'%PDF-synthetic', 'application/pdf')])
def test_unsupported_content_is_preserved_and_never_promoted(raw, mime):
    value = resource(data=raw); value['content'][0]['attachment']['contentType'] = mime
    result = manifest(value); row = result.manifest()['attachments'][0]
    assert result.attachment_bytes(0) == raw
    assert row['text_review_allowed'] is False
    assert result.manifest()['requires_reconciliation'] is True


def test_diagnostic_report_presented_forms_and_rtf_use_existing_contract():
    value = {'resourceType': 'DiagnosticReport', 'id': 'synthetic', 'status': 'final',
             'subject': {'reference': 'Patient/synthetic'},
             'presentedForm': [{'contentType': 'text/rtf',
                                'data': base64.b64encode(br'{\rtf1\ansi SYNTHETIC}').decode()}]}
    result = manifest(value)
    assert result.envelope(0).manifest()['format'] == 'rtf'
    assert result.manifest()['attachments'][0]['text_review_allowed'] is True
    assert result.manifest()['clinical_use_authorized'] is False


@pytest.mark.parametrize('invalid', ['%%%', '', 3])
def test_malformed_inline_data_is_recorded_without_losing_source_bytes(invalid):
    value = resource(); value['content'][0]['attachment']['data'] = invalid
    result = manifest(value)
    assert result.manifest()['attachments'][0]['content_availability'] == 'refused'
    assert result.original_bytes() == json.dumps(value, indent=2).encode()


def test_duplicate_transition_and_changed_unknown_version_remain_conservative():
    old = manifest(resource(data=b'<p>SYNTHETIC A</p>'))
    same = manifest(resource(data=b'<p>SYNTHETIC A</p>'))
    duplicate = reconcile_attachment_version(old, same)
    assert duplicate['state'] == 'duplicate' and duplicate['invalidated'] is False
    changed = manifest(resource(data=b'<p>SYNTHETIC B</p>'))
    conflict = reconcile_attachment_version(old, changed)
    assert conflict['state'] == 'conflict' and conflict['invalidated'] is True
    assert conflict['previous_manifest_id'] == old.id
    assert conflict['current_manifest_id'] == changed.id
    assert reconcile_attachment_version(changed, changed, prior_invalidated=True)['invalidated'] is True
    assert conflict['allows_completion'] is False


def test_opaque_versions_do_not_order_and_cancellation_invalidation_is_sticky():
    old = manifest(resource(version='999', data=b'<p>SYNTHETIC</p>'))
    changed = manifest(resource(version='1', data=b'<p>SYNTHETIC</p>'))
    assert reconcile_attachment_version(old, changed)['state'] == 'unknown'
    cancelled = manifest(resource(version='2', status='entered-in-error'))
    assert reconcile_attachment_version(changed, cancelled)['invalidated'] is True
    assert reconcile_attachment_version(None, cancelled)['invalidated'] is True


@pytest.mark.parametrize('change', ['source', 'patient', 'resource'])
def test_reconciliation_refuses_cross_compartment_or_identity(change):
    value = resource()
    other_source = SOURCE
    if change == 'source':
        other_source = SourceIdentity('other', 'epic')
    if change == 'patient':
        value['subject']['reference'] = 'Patient/other'
    if change == 'resource':
        value['id'] = 'other'
    with pytest.raises(ValueError):
        reconcile_attachment_version(manifest(resource()), manifest(value, other_source))


def test_uri_never_supplies_patient_or_resource_mapping():
    value = resource(url='https://untrusted.invalid/Patient/mapped/Binary/1')
    del value['subject']
    with pytest.raises(ValueError): manifest(value)
    value = resource(patient='https://untrusted.invalid/Patient/mapped')
    with pytest.raises(ValueError): manifest(value)


def test_rejects_duplicate_json_keys_and_non_synthetic_or_nonbytes_input():
    with pytest.raises(ValueError): AttachmentManifest.from_resource(b'{"id":"a","id":"b"}', SOURCE, synthetic_only=True)
    with pytest.raises(ValueError): AttachmentManifest.from_resource(b'{}', SOURCE, synthetic_only=False)
    with pytest.raises(ValueError): AttachmentManifest.from_resource('{}', SOURCE, synthetic_only=True)


def test_attachment_removal_and_same_version_status_collision_invalidate():
    value = resource(version='fixed', data=b'<p>SYNTHETIC</p>')
    old = manifest(value)
    changed = copy.deepcopy(value); changed['content'] = []
    assert reconcile_attachment_version(old, manifest(changed))['invalidated'] is True
    changed = copy.deepcopy(value); changed['status'] = 'entered-in-error'
    assert reconcile_attachment_version(old, manifest(changed))['invalidated'] is True


def test_envelope_carries_explicit_patient_identity_without_uri_aliasing():
    from src.clinloop_engine.clinical_identity import PatientIdentity
    result = manifest(resource(data=b'<p>SYNTHETIC</p>'))
    assert result.envelope(0).manifest()['patient'] == PatientIdentity(SOURCE, 'synthetic').id


@pytest.mark.parametrize('mutation', ['too_many', 'oversized_inline', 'noncanonical_type', 'nan'])
def test_bounds_and_ambiguous_input_fail_closed(mutation):
    value = resource()
    if mutation == 'too_many': value['content'] *= 101
    if mutation == 'oversized_inline':
        value['content'][0]['attachment']['data'] = base64.b64encode(b'x' * (5 * 1024 * 1024 + 1)).decode()
        # Refused inline content retains exact source; it never yields an envelope.
        assert manifest(value).manifest()['attachments'][0]['content_availability'] == 'refused'
        return
    if mutation == 'noncanonical_type': value['content'] = {}
    if mutation == 'nan': value['extra'] = float('nan')
    with pytest.raises(ValueError): manifest(value)
