"""Opt-in Epic research transport. No production environment activation.

A negotiated resource list describes acquisition availability, never clinical
completeness. Missing grants, unsupported resources, outcomes and unknown
versions remain unresolved. No vendor identifier rewriting is performed.
"""
from dataclasses import dataclass
import hashlib
import json
import re
import time
from urllib.parse import urlsplit

from .bulk_fhir import BulkFHIRClient, EXPORT_TYPES
from .fhir_sync import FHIRClient, FHIRSyncError
from .fhir_ingest import _patient_id

BULK_OPERATIONS = ('kickoff', 'status', 'file', 'delete')


@dataclass(frozen=True)
class EpicProfile:
    requested_types: tuple
    granted_scopes: tuple | None
    resource_types: tuple
    unsupported: tuple
    bulk_permissions: tuple

    @property
    def bulk_ready(self):
        return all(value is True for _, value in self.bulk_permissions)

    @classmethod
    def negotiate(cls, requested_types, granted_scopes, capability_statement, bulk_permissions):
        requested = tuple(requested_types)
        if (not requested or len(set(requested)) != len(requested)
                or any(not isinstance(t, str) or not re.fullmatch('[A-Z][A-Za-z]+', t) for t in requested)):
            raise FHIRSyncError('Invalid Epic requested resource profile')
        if granted_scopes is None:
            grants = None
        elif isinstance(granted_scopes, str):
            grants = tuple(granted_scopes.split())
        elif isinstance(granted_scopes, (list, tuple)) and all(isinstance(s, str) for s in granted_scopes):
            grants = tuple(granted_scopes)
        else:
            raise FHIRSyncError('Invalid Epic granted scope evidence')
        # Exact, per-resource SMART v1/v2 read/search scopes only. Wildcards and
        # write scopes never silently authorize acquisition through this profile.
        available = set()
        try:
            if (capability_statement.get('resourceType') != 'CapabilityStatement'
                    or capability_statement.get('fhirVersion') != '4.0.1'):
                raise ValueError()
            for rest in capability_statement.get('rest', []):
                if rest.get('mode') == 'server':
                    for row in rest.get('resource', []):
                        if any(i.get('code') == 'search-type' for i in row.get('interaction', [])):
                            available.add(row['type'])
        except (AttributeError, TypeError, KeyError, ValueError):
            raise FHIRSyncError('Invalid Epic R4 capability evidence') from None
        supported, unsupported = [], []
        for rtype in requested:
            if grants is None or not any(s in (grants or ()) for s in
                    (f'system/{rtype}.read', f'system/{rtype}.rs')):
                reason = 'scope_not_granted' if grants is not None else 'scope_unknown'
            elif rtype not in available:
                reason = 'search_not_advertised'
            elif rtype not in EXPORT_TYPES:
                reason = 'adapter_unsupported'
            else:
                supported.append(rtype)
                continue
            unsupported.append((rtype, reason))
        if not isinstance(bulk_permissions, dict) or any(k not in BULK_OPERATIONS for k in bulk_permissions):
            raise FHIRSyncError('Invalid Epic bulk authorization evidence')
        permissions = tuple((key, bulk_permissions.get(key) is True) for key in BULK_OPERATIONS)
        return cls(requested, grants, tuple(supported), tuple(unsupported), permissions)


class EpicFHIRClient(FHIRClient):
    """Explicit patient acquisition; no global patient/change-feed discovery."""
    def __init__(self, base_url, *, profile, **kwargs):
        if not isinstance(profile, EpicProfile) or not profile.resource_types:
            raise FHIRSyncError('Epic search requires a nonempty negotiated profile')
        super().__init__(base_url, **kwargs)
        self.profile = profile

    def changed_patients(self, since):
        raise FHIRSyncError('Epic research search requires an explicitly authorized patient cohort')

    def patient_history(self, patient_id):
        if not isinstance(patient_id, str) or not re.fullmatch('[A-Za-z0-9.-]{1,64}', patient_id):
            raise FHIRSyncError('Invalid Epic patient identity')
        resources, seen = [], {}
        for rtype in self.profile.resource_types:
            categories = ('laboratory', 'vital-signs') if rtype == 'Observation' else (None,)
            for category in categories:
                params = {'_id': patient_id} if rtype == 'Patient' else {'patient': f'Patient/{patient_id}'}
                if category:
                    params['category'] = category
                for resource in self.search(rtype, params):
                    owner = resource.get('id') if rtype == 'Patient' else _patient_id(resource)
                    if owner != patient_id:
                        raise FHIRSyncError('Epic history has unverified patient identity')
                    key = (resource['resourceType'], resource['id'])
                    digest = hashlib.sha256(json.dumps(resource, sort_keys=True).encode()).digest()
                    if key in seen:
                        if seen[key] != digest:
                            raise FHIRSyncError('Epic history contains conflicting resource representations')
                        continue
                    seen[key] = digest
                    resources.append(resource)
                    if len(resources) > self.max_resources:
                        raise FHIRSyncError('Epic history exceeds resource budget')
        return resources


class EpicBulkFHIRClient(BulkFHIRClient):
    """Group-only full exports, exact owned jobs, bounded outcome refusal."""
    def __init__(self, base_url, *, profile, group_id, bulk_request_base, source_identity,
                 max_patients=20, **kwargs):
        if (not isinstance(profile, EpicProfile) or not profile.bulk_ready
                or 'Patient' not in profile.resource_types or not group_id or source_identity is None):
            raise FHIRSyncError('Epic bulk requires negotiated grants, four permissions, Group and source evidence')
        source_identity.require_endpoint(base_url)
        source_identity.require_endpoint(bulk_request_base)
        base, jobs = urlsplit(base_url), urlsplit(bulk_request_base)
        if (base.scheme, base.netloc) != (jobs.scheme, jobs.netloc) or not jobs.path.endswith('/BulkRequest'):
            raise FHIRSyncError('Epic bulk requires the exact approved BulkRequest endpoint')
        if type(max_patients) is not int or not 1 <= max_patients <= 20:
            raise FHIRSyncError('Invalid Epic patient budget')
        limits = {'max_files': 40, 'max_bytes': 32*1024*1024, 'max_resources': 5000, 'max_wait_seconds': 180}
        for key, ceiling in limits.items():
            value = kwargs.setdefault(key, ceiling)
            if type(value) not in (int, float) or not 0 < value <= ceiling:
                raise FHIRSyncError('Epic research budget exceeds frozen ceiling')
        if 'resource_types' in kwargs or 'output_format' in kwargs:
            raise FHIRSyncError('Epic profile controls requested types and output format')
        super().__init__(base_url, group_id=group_id, source_identity=source_identity,
                         resource_types=list(profile.resource_types), output_format=None, **kwargs)
        self.profile, self.bulk_request_base = profile, bulk_request_base.rstrip('/')
        self.max_patients, self._owned_jobs, self.error_ledger = max_patients, set(), []
        self._run_started = None

    def _job_url(self, url):
        parsed = urlsplit(url)
        prefix = self.bulk_request_base + '/'
        # Exactly one opaque job segment; never a base or sibling resource URL.
        return (isinstance(url, str) and url.startswith(prefix) and not parsed.query and not parsed.fragment
                and re.fullmatch('[A-Za-z0-9.-]{1,256}', url[len(prefix):]) is not None)

    def kick_off(self, since):
        self._run_started = time.monotonic()
        self.error_ledger = []
        job = super().kick_off(None)
        if not self._job_url(job):
            raise FHIRSyncError('Epic kickoff returned an unverified job URL')
        self._owned_jobs.add(job)
        return job

    def cancel(self, status_url):
        if status_url in self._owned_jobs:
            super().cancel(status_url)

    def _request(self, method, url, **kwargs):
        if method != 'DELETE' and self._run_started is not None and time.monotonic() - self._run_started > self.max_wait_seconds:
            raise FHIRSyncError('Epic export exceeded elapsed-time budget')
        return super()._request(method, url, **kwargs)

    def wait(self, status_url):
        if status_url not in self._owned_jobs:
            raise FHIRSyncError('Epic status job is not owned by this client')
        manifest = super().wait(status_url)
        if (not isinstance(manifest, dict) or not isinstance(manifest.get('output'), list)
                or not isinstance(manifest.get('error', []), list)
                or len(manifest['output']) + len(manifest.get('error', [])) > self.max_files
                or type(manifest.get('requiresAccessToken', True)) is not bool):
            raise FHIRSyncError('Epic export manifest is malformed or exceeds file budget')
        for field in ('link', 'deleted', 'outcome'):
            if field in manifest and (not isinstance(manifest[field], list) or manifest[field]):
                raise FHIRSyncError('Epic export has unsupported pagination or additional content')
        for item in manifest['output'] + manifest.get('error', []):
            if not isinstance(item, dict) or not isinstance(item.get('url'), str):
                raise FHIRSyncError('Epic manifest file description is malformed')
            self.source_identity.require_request_url(item['url'])
            # Request-bound files only, not arbitrary resources in an approved path.
            if not item['url'].startswith(status_url + '/') or urlsplit(item['url']).query or urlsplit(item['url']).fragment:
                raise FHIRSyncError('Epic manifest file is not bound to the owned job')
        if any(item.get('type') not in self.resource_types for item in manifest['output']):
            raise FHIRSyncError('Epic manifest resource type was not negotiated')
        errors = manifest.get('error', [])
        if any(item.get('type') != 'OperationOutcome' for item in errors):
            raise FHIRSyncError('Epic error manifest is malformed')
        if errors:
            total, count, started = 0, 0, time.monotonic()
            for item in errors:
                digest, pending, issues = hashlib.sha256(), bytearray(), 0
                with self._file_response(item['url'], manifest.get('requiresAccessToken', True)) as response:
                    if response.status_code != 200:
                        raise FHIRSyncError('Epic error file retrieval failed')
                    def inspect(line):
                        nonlocal count, issues
                        try:
                            row = json.loads(line)
                            if row.get('resourceType') != 'OperationOutcome' or not isinstance(row.get('issue'), list) or not row['issue']:
                                raise ValueError()
                            if any(not isinstance(i, dict) or i.get('severity') not in {'fatal','error','warning','information'} for i in row['issue']):
                                raise ValueError()
                            issues += len(row['issue']); count += 1
                        except (AttributeError, ValueError, UnicodeError):
                            raise FHIRSyncError('Epic error file contains invalid outcomes') from None
                        if count > self.max_resources or issues > self.max_resources:
                            raise FHIRSyncError('Epic error file exceeds outcome budget')
                    for chunk in response.iter_content(8192):
                        total += len(chunk); digest.update(chunk); pending.extend(chunk)
                        if (total > self.max_bytes or time.monotonic() - started > self.max_wait_seconds
                                or (self._run_started is not None and time.monotonic() - self._run_started > self.max_wait_seconds)):
                            raise FHIRSyncError('Epic error files exceed resource budget')
                        while b'\n' in pending:
                            line, _, rest = pending.partition(b'\n'); pending = bytearray(rest)
                            if len(line) > self.max_line_bytes:
                                raise FHIRSyncError('Epic error outcome exceeds line budget')
                            if line.strip(): inspect(line)
                        if len(pending) > self.max_line_bytes:
                            raise FHIRSyncError('Epic error outcome exceeds line budget')
                    if pending.strip(): inspect(pending)
                self.error_ledger.append({'sha256': digest.hexdigest(), 'issues': issues})
            raise FHIRSyncError('Epic export reported incomplete data; no records imported or cursor advanced')
        return manifest

    def download(self, manifest):
        # download is public on the base client: enforce ownership even when a
        # caller bypasses wait/staged_changes with a supplied manifest.
        if (not isinstance(manifest, dict) or not isinstance(manifest.get('output'), list)
                or len(manifest['output']) > self.max_files
                or any(manifest.get(field) for field in ('error', 'link', 'deleted', 'outcome'))
                or type(manifest.get('requiresAccessToken', True)) is not bool):
            raise FHIRSyncError('Epic download requires a bounded owned manifest')
        for item in manifest['output']:
            if (not isinstance(item, dict) or not isinstance(item.get('url'), str)
                    or not any(item['url'].startswith(job + '/') for job in self._owned_jobs)):
                raise FHIRSyncError('Epic download file is not bound to an owned job')
            if item.get('type') not in self.resource_types:
                raise FHIRSyncError('Epic download resource type was not negotiated')
            self.source_identity.require_request_url(item['url'])
            parsed = urlsplit(item['url'])
            if parsed.query or parsed.fragment:
                raise FHIRSyncError('Epic download file is not bound to an owned job')
        patients = set()
        for resource in super().download(manifest):
            if self._run_started is not None and time.monotonic() - self._run_started > self.max_wait_seconds:
                raise FHIRSyncError('Epic export exceeded elapsed-time budget')
            patients.add(resource['id'] if resource['resourceType'] == 'Patient' else _patient_id(resource))
            if len(patients) > self.max_patients:
                raise FHIRSyncError('Epic export exceeds patient budget')
            yield resource
