"""T20 offline exact-artifact qualification. Never authorizes clinical deployment.

An externally pinned manifest digest is required to verify a package. A hash is
not a signature, clinical approval, vulnerability scan or remote audit anchor.
No environment configuration, model execution, network or shared store is used.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import os

MAX_FILE_BYTES=16*1024*1024
MAX_TOTAL_BYTES=128*1024*1024
MAX_FILES=10000
CONFIG={'profile':'core','network':'disabled','inference':False,'epic_sync':False,
        'imaging':False,'emergency_access':False,'real_patient_data':False,
        'retention':'synthetic-copy-only-no-automatic-erasure'}
# Current receipt/manifest output is external to the execution package. A
# committed archive lives here but cannot recursively attest to its own hash.
DERIVED_EVIDENCE='qualification/t20/'
SECRET=re.compile(rb'(?m)^-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b')

class ReleaseError(ValueError):
    def __init__(self):super().__init__('Release integrity requires accountable review')

def require(value):
    if not value:raise ReleaseError()

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def digest(value):return hashlib.sha256(canonical(value).encode('utf8')).hexdigest()

def inventory(root):
    """Bind all package inputs, including untracked additions. Reject unsafe paths.

    Tests/evidence are separately content-bound below; no live DB, key or secret
    file may be included. Scan bytes without returning matching secret content.
    """
    root=Path(root).resolve()
    try:
        # Enumerate physical package bytes, not Git's ignore-filtered view.
        names=[];pending=[root];visited=0
        while pending:
            folder=pending.pop()
            with os.scandir(folder) as entries:
                for entry in entries:
                    visited+=1;require(visited<=MAX_FILES*3)
                    path=Path(entry.path);relative=path.relative_to(root)
                    if relative.parts[0]=='.git' or entry.name in {'__pycache__','.pytest_cache'}:continue
                    require(not entry.is_symlink())
                    if entry.is_dir(follow_symlinks=False):pending.append(path)
                    elif not entry.name.endswith(('.pyc','.pyo')):names.append(str(relative))
        rows={};total=0
        for name in sorted(set(names)-{''}):
            p=Path(name)
            if name.startswith(DERIVED_EVIDENCE):continue
            # Include unknown directories too: a new import-shadow package or
            # deployment asset cannot hide behind an unrecognised root name.
            chosen=p.parts[0] not in {'docs','tests','qualification'}
            evidence=not chosen
            target=root/p
            require(not p.is_absolute() and '..' not in p.parts)
            require(all(not parent.is_symlink() for parent in [target,*target.parents] if parent.is_relative_to(root)))
            require(target.is_file() and target.resolve().is_relative_to(root))
            size=target.stat().st_size;total+=size
            require(size<=MAX_FILE_BYTES and total<=MAX_TOTAL_BYTES and len(rows)<MAX_FILES)
            with target.open('rb') as stream:raw=stream.read(MAX_FILE_BYTES+1)
            require(len(raw)==size and len(raw)<=MAX_FILE_BYTES)
            if chosen:
                require(p.suffix not in {'.sqlite','.sqlite3','.db','.key','.pem'} and not p.name.startswith('.env'))
                require(SECRET.search(raw) is None)
            rows[name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':size,'kind':'runtime' if chosen else 'verification_evidence'}
        require(bool(rows) and 'requirements.lock' in rows and 'docs/regulatory/sbom.cdx.json' in rows)
        return rows
    except (OSError,ValueError):raise ReleaseError() from None


def build(root,mode,*,configuration=None):
    require(mode in {'synthetic-demo','clinical-release'})
    require(configuration is None or type(configuration) is dict and canonical(configuration)==canonical(CONFIG))
    rows=inventory(root)
    return {'schema':'clinloop.release-integrity.v1','mode':mode,'artifacts':rows,
        'artifact_root':digest(rows),'configuration':dict(CONFIG),
        'entrypoint':('src.clinloop_engine.research_preview:create_preview' if mode=='synthetic-demo' else 'none-clinical-release-blocked'),
        'eligibility':'offline_synthetic_verification_only' if mode=='synthetic-demo' else 'blocked',
        'clinical_use_authorized':False,'approvals':'pending_accountable_human_reviews',
        'pending_exclusions':[f'XP{i:02d}' for i in range(1,12)],
        'pending_evidence':['independent clinical validation and site intended-use approval',
            'current dependency advisory and artifact origin verification',
            'identity-provider lifecycle, encryption, retention and independent audit anchoring',
            'eleven T19B release scope decisions','independent security, privacy and institutional review'],
        'model_policy':{'enabled':[],'qualified_for_clinical_use':[],
            'identity':'exact runtime/parser/prompt/profile/config/catalogue bytes in artifacts; no mutable model-name approval'},
        'limits':{'files':MAX_FILES,'file_bytes':MAX_FILE_BYTES,'total_bytes':MAX_TOTAL_BYTES},
        'approval_warning':'Hashes and passing synthetic tests cannot establish clinical approval or tamper-proof provenance'}


def verify(root,manifest,trusted_digest):
    """Rebuild expected structure; neither edited booleans nor self-hashes grant eligibility."""
    try:
        require(type(trusted_digest) is str and re.fullmatch('[0-9a-f]{64}',trusted_digest))
        require(digest(manifest)==trusted_digest)
        require(manifest==build(root,manifest['mode'],configuration=manifest['configuration']))
    except (KeyError,TypeError,ValueError,RecursionError):raise ReleaseError() from None
    return {'integrity':'verified','clinical_use_authorized':False,'eligibility':manifest['eligibility']}


def require_eligible(root,manifest,trusted_digest):
    result=verify(root,manifest,trusted_digest)
    require(manifest['mode']=='synthetic-demo' and result['eligibility']=='offline_synthetic_verification_only')
    return result
