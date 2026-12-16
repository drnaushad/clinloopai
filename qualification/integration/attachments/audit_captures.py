"""Offline synthetic capture qualification; stdout contains only bounded counts.

Original capture files stay read-only at /captures/private/objects. Report resource
views are canonical JSON serializations, never claimed as original transport bytes.
Exact original capture SHA-256 links remain in private provenance outside checkout.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from src.clinloop_engine.attachment_reconciliation import AttachmentManifest
from src.clinloop_engine.source_identity import SourceIdentity


def main():
    captures, output = Path('/captures'), Path('/evidence')
    receipt = json.loads((captures / 'receipt.json').read_text())
    assert receipt['synthetic_only'] is True and receipt['acquisition_complete'] is True
    source = SourceIdentity('synthetic-epic-sandbox', 'captured-export')
    private = output / 'private'
    private.mkdir(mode=0o700, exist_ok=False)
    counts, seen, groups, capture_count, total = Counter(), {}, {}, 0, 0
    provenance = []
    for entry in receipt['originals']:
        if not entry.get('complete') or entry.get('http', 0) >= 400:
            continue
        raw = (captures / 'private' / 'objects' / (entry['sha256'] + '.bytes')).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == entry['sha256'] and len(raw) == entry['bytes']
        total += len(raw); capture_count += 1
        assert total <= 32 * 1024 * 1024
        try:
            body = json.loads(raw)
            rows = [e['resource'] for e in body.get('entry', []) if 'resource' in e] if body.get('resourceType') == 'Bundle' else [body]
        except json.JSONDecodeError:
            rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        for resource in rows:
            if resource.get('resourceType') not in {'DocumentReference', 'DiagnosticReport'}:
                continue
            view = json.dumps(resource, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
            key = hashlib.sha256(view).hexdigest()
            provenance.append({'capture_sha256': entry['sha256'], 'resource_view_sha256': key,
                               'resource_view_serialization': 'canonical JSON; not original transport bytes'})
            if key in seen:
                counts['exact_resource_duplicates'] += 1
                continue
            try:
                manifest = AttachmentManifest.from_resource(view, source, synthetic_only=True)
            except ValueError:
                counts['resource_contract_refused'] += 1
                continue
            seen[key] = manifest
            state = manifest.manifest()
            counts[state['resource_reference'].split('/')[0]] += 1
            counts['server_version_present' if state['server_version'] else 'server_version_unknown'] += 1
            groups.setdefault((state['subject_reference'], state['resource_reference']), []).append(manifest)
            for attachment in state['attachments']:
                counts['url_' + attachment['attachment_url_availability']] += 1
                counts['content_' + attachment['content_availability']] += 1
                counts['extraction_' + attachment['extraction_status']] += 1
            path = private / (manifest.id + '.json')
            path.write_text(json.dumps(state, sort_keys=True, indent=2)); path.chmod(0o600)
    for manifests in groups.values():
        if len(manifests) > 1:
            counts['identity_groups_with_distinct_content'] += 1
            counts['distinct_content_requiring_unordered_reconciliation'] += len(manifests)
    path = private / 'capture-provenance.json'
    path.write_text(json.dumps(provenance, sort_keys=True)); path.chmod(0o600)
    print(json.dumps({'schema': 'clinloop.integration.attachment-audit.v1', 'synthetic_only': True,
                      'network_calls': 0, 'capture_artifacts_verified': capture_count, 'capture_bytes_verified': total,
                      'counts': dict(counts), 'original_transport_bytes': 'retained unchanged in external read-only capture store',
                      'resource_views': 'canonical JSON projections linked privately to exact original capture hashes',
                      'ordering': 'unknown; conflicting versions not promoted to source truth',
                      'source_identity': 'explicit synthetic research compartment, not source authentication',
                      'clinical_document_completeness': 'unknown', 'source_graph_integration_qualified': False,
                      'clinical_use_authorized': False, 'authorizes_closure': False}, indent=2))


if __name__ == '__main__':
    main()
