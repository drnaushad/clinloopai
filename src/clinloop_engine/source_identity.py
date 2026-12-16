"""Trusted source compartments. Draft: isolation is not patient authorization.

One clinical SQLite database belongs to one configured institution/source. URLs
in documents never configure that identity. Legacy unbound libraries remain for
synthetic/offline compatibility; they cannot establish clinical provenance.
"""
from dataclasses import dataclass
import hashlib
import json
import os
import re
from urllib.parse import urlsplit, urlunsplit

ERROR = 'FHIR source identity is unresolved or conflicting; human reconciliation required'
_ID = r'[A-Za-z0-9.-]{1,64}'
_REL = re.compile(r'([A-Z][A-Za-z0-9]+)/(' + _ID + r')(?:/_history/(' + _ID + r'))?$')


def _base(url):
    if not isinstance(url, str) or '%' in url or '\\' in url or any(c.isspace() for c in url):
        raise ValueError(ERROR)
    p = urlsplit(url)
    if (not p.hostname or p.username or p.password or p.query or p.fragment
            or p.scheme not in {'http', 'https'}
            or (p.scheme != 'https' and p.hostname not in {'localhost', '127.0.0.1', '::1'})
            or any(x in {'.', '..'} for x in p.path.split('/')) or '//' in p.path):
        raise ValueError(ERROR)
    try:
        p.port
    except ValueError:
        raise ValueError(ERROR) from None
    return urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip('/'), '', ''))


def absolute_identity(ref):
    """Return (base, relative identity) only for a syntactic absolute FHIR ref."""
    if not isinstance(ref, str) or not ref.lower().startswith(('https://', 'http://')):
        return None
    p = urlsplit(ref)
    match = re.search(r'/([A-Z][A-Za-z0-9]+)/(' + _ID + r')(?:/_history/(' + _ID + r'))?$', p.path)
    if not match:
        return None
    endpoint = _base(urlunsplit((p.scheme, p.netloc, p.path[:match.start()], p.query, p.fragment)))
    return endpoint, match.group(0).lstrip('/')


@dataclass(frozen=True)
class SourceIdentity:
    institution: str
    source: str
    endpoints: tuple = ()

    def __post_init__(self):
        if any(not isinstance(s, str) or not re.fullmatch(_ID, s) for s in (self.institution, self.source)):
            raise ValueError(ERROR)
        if not isinstance(self.endpoints, (tuple, list)) or any(not isinstance(s, str) for s in self.endpoints):
            raise ValueError(ERROR)
        object.__setattr__(self, 'endpoints', tuple(sorted({_base(e) for e in self.endpoints})))

    @property
    def key(self):
        return hashlib.sha256(json.dumps([self.institution, self.source], separators=(',', ':')).encode()).hexdigest()

    def descriptor(self):
        return {'institution': self.institution, 'source': self.source, 'namespace': self.key}

    def require_request_url(self, url):
        """Keep authenticated paging/export jobs inside approved source paths."""
        if not isinstance(url, str):
            raise ValueError(ERROR)
        parsed = urlsplit(url)
        if parsed.fragment:
            raise ValueError(ERROR)
        target = _base(urlunsplit((parsed.scheme, parsed.netloc, parsed.path, '', '')))
        if not any(target == base or target.startswith(base + '/') for base in self.endpoints):
            raise ValueError(ERROR)

    def require_endpoint(self, endpoint):
        if _base(endpoint) not in self.endpoints:
            raise ValueError(ERROR)


def source_from_env(required=False):
    values = [os.environ.get(k, '').strip() for k in
              ('CLINLOOP_INSTITUTION_ID', 'CLINLOOP_SOURCE_ID', 'CLINLOOP_SOURCE_ENDPOINTS')]
    if not any(values):
        if required:
            raise ValueError(ERROR)
        return None
    if not all(values[:2]):
        raise ValueError(ERROR)
    return SourceIdentity(values[0], values[1], tuple(v.strip() for v in values[2].split(',') if v.strip()))


def entries(data):
    if isinstance(data, dict) and data.get('resourceType') == 'Bundle':
        rows = data.get('entry', [])
        if not isinstance(rows, list) or any(not isinstance(e, dict) or not isinstance(e.get('resource'), dict) for e in rows):
            raise ValueError(ERROR)
        return rows
    rows = [data] if isinstance(data, dict) else data
    if not isinstance(rows, (list, tuple)) or any(not isinstance(r, dict) for r in rows):
        raise ValueError(ERROR)
    return [{'resource': r} for r in rows]


def _patient_refs(resource):
    refs = [resource.get(f) for f in ('subject', 'patient', 'for')]
    participants = resource.get('participant') or []
    if not isinstance(participants, list):
        raise ValueError(ERROR)
    refs.extend(p.get('actor') for p in participants if isinstance(p, dict))
    return refs


def clinical_references(resource):
    """Only evidence/episode relationships, excluding authors and performers."""
    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get('reference'), str):
                yield node['reference']
            for value in node.values():
                yield from walk(value)
        elif isinstance(node, list):
            for value in node:
                yield from walk(value)
    for field in ('result', 'basedOn', 'specimen', 'focus', 'derivedFrom', 'partOf', 'report', 'encounter'):
        yield from walk(resource.get(field))


def validate_source_scope(data, identity=None):
    """Refuse mixed authorities before aliases or subject IDs lose their context.

    Without trusted configuration a single upload is only a local research
    compartment, never a verified institution. No reference is fetched.
    """
    if identity is not None and not isinstance(identity, SourceIdentity):
        raise ValueError(ERROR)
    rows = entries(data)
    aliases = {e.get('fullUrl'): e['resource'].get('resourceType', '') + '/' + str(e['resource'].get('id', ''))
               for e in rows if isinstance(e.get('fullUrl'), str)}
    endpoints = set()

    def reference(value):
        if not isinstance(value, str):
            raise ValueError(ERROR)
        absolute = absolute_identity(value)
        if absolute:
            endpoint, relative = absolute
            endpoints.add(endpoint)
            if identity is not None:
                identity.require_endpoint(endpoint)
            return relative
        if identity is not None and value.lower().startswith(('http:', 'https:')):
            # A canonical resource fullUrl alias may be opaque; it still needs
            # an explicitly approved endpoint prefix, never an origin wildcard.
            if value not in aliases or not any(value.startswith(b + '/') for b in identity.endpoints):
                raise ValueError(ERROR)
        if '://' in value and not value.lower().startswith(('https://', 'http://')):
            raise ValueError(ERROR)
        # Reject deceptive path prefixes rather than letting a suffix regex
        # reinterpret them as a same-source Patient/<id> reference.
        if (identity is not None and '/' in value and not _REL.fullmatch(value)
                and value not in aliases and not value.startswith(('urn:', '#'))):
            raise ValueError(ERROR)
        return aliases.get(value, value)

    def walk(node):
        if isinstance(node, dict):
            if 'reference' in node:
                reference(node['reference'])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    for entry in rows:
        if entry.get('fullUrl'):
            value = reference(entry['fullUrl'])
            if absolute_identity(entry['fullUrl']) and value.split('/_history/')[0] != (
                    entry['resource'].get('resourceType', '') + '/' + str(entry['resource'].get('id', ''))):
                raise ValueError(ERROR)
        resource = entry['resource']
        subjects = set()
        for node in _patient_refs(resource):
            if isinstance(node, dict) and isinstance(node.get('reference'), str):
                value = reference(node['reference']).split('/_history/')[0]
                if value.startswith('Patient/'):
                    subjects.add(value)
        if len(subjects) > 1:
            raise ValueError(ERROR)
        walk(resource)
    if identity is None and len(endpoints) > 1:
        raise ValueError(ERROR)
    # Never let a result/order/specimen edge transfer another person's facts.
    # Check only supplied resources; no URL fetch or inherited subject identity.
    owners = {}
    for e in rows:
        r = e['resource']
        refs = _patient_refs(r)
        person = next((reference(x['reference']).split('/_history/')[0] for x in refs
                       if isinstance(x, dict) and isinstance(x.get('reference'), str)
                       and reference(x['reference']).startswith('Patient/')), None)
        key = str(r.get('resourceType')) + '/' + str(r.get('id'))
        if person:
            if key in owners and owners[key] != person:
                raise ValueError(ERROR)
            owners[key] = person
    for e in rows:
        r = e['resource']; owner = owners.get(str(r.get('resourceType')) + '/' + str(r.get('id')))
        if owner:
            for ref in clinical_references(r):
                target = reference(ref).split('/_history/')[0]
                if target in owners and owners[target] != owner:
                    raise ValueError(ERROR)


def canonical_reference(value, aliases):
    value = aliases.get(value, value)
    absolute = absolute_identity(value)
    return absolute[1] if absolute else value
