"""Frozen T20 artifact security contracts; synthetic files only, no approval claims."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import shutil

import pytest

pytestmark=pytest.mark.skipif(shutil.which("git") is None,reason="Git required by frozen copied-checkout fixture; exact host complement required")

ROOT=Path(__file__).resolve().parents[1]

def api():
    from src.clinloop_engine import release_integrity as r
    return r

@pytest.fixture
def release(tmp_path):
    root=tmp_path/'checkout';root.mkdir()
    subprocess.run(['git','init','-q',str(root)],check=True)
    for name,text in {'src/engine.py':'# synthetic engine\n','requirements.lock':'example==1.0\n',
       'docs/regulatory/sbom.cdx.json':'{}', 'docs/T19B_AUTHORIZATION_MATRIX.json':'{}',
       'data/demo_reports.json':'{}', 'Dockerfile':'FROM pinned\n'}.items():
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
    return root


def test_manifest_modes_are_separate_and_never_authorize_clinical_use(release):
    r=api();demo=r.build(release,'synthetic-demo');clinical=r.build(release,'clinical-release')
    assert demo['mode']!=clinical['mode']
    assert demo['clinical_use_authorized'] is clinical['clinical_use_authorized'] is False
    assert len(clinical['pending_exclusions'])==11
    assert clinical['eligibility']=='blocked'
    r.verify(release,demo,r.digest(demo))
    with pytest.raises(r.ReleaseError):r.require_eligible(release,clinical,r.digest(clinical))

@pytest.mark.parametrize('name',['src/engine.py','src/new_parser.py','requirements.lock','docs/regulatory/sbom.cdx.json',
    'data/demo_reports.json','Dockerfile','src/config/prompt.txt'])
def test_source_dependency_model_prompt_and_evidence_changes_invalidate(release,name):
    r=api();m=r.build(release,'synthetic-demo');p=release/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('changed')
    with pytest.raises(r.ReleaseError):r.verify(release,m,r.digest(m))


def test_modified_manifest_cannot_self_certify_without_trusted_pin(release):
    r=api();m=r.build(release,'synthetic-demo');pin=r.digest(m);m['clinical_use_authorized']=True
    with pytest.raises(r.ReleaseError):r.verify(release,m,pin)
    with pytest.raises(r.ReleaseError):r.verify(release,m,r.digest(m))

@pytest.mark.parametrize('unsafe',[{'inference':True},{'epic_sync':True},{'imaging':True},{'emergency_access':True},
    {'network':'enabled'},{'profile':'research'},{'retention':'forever'},{'unknown':'x'}])
def test_unknown_or_expanded_config_fails_closed(release,unsafe):
    r=api()
    with pytest.raises(r.ReleaseError):r.build(release,'synthetic-demo',configuration=unsafe)


def test_symlinks_and_secret_material_refuse_without_content_disclosure(release,tmp_path):
    r=api();private='SYNTHETIC-PRIVATE-CONTENT';p=tmp_path/'foreign';p.write_text(private)
    (release/'src/linked.py').symlink_to(p)
    with pytest.raises(r.ReleaseError) as out:r.build(release,'synthetic-demo')
    assert private not in str(out.value)
    (release/'src/linked.py').unlink()
    (release/'src/key.pem').write_text('-----BEGIN PRIVATE KEY-----\n'+private)
    with pytest.raises(r.ReleaseError) as out:r.build(release,'synthetic-demo')
    assert private not in str(out.value)


def test_inventory_is_bounded_and_deterministic(release):
    r=api();a=r.build(release,'synthetic-demo');assert a==r.build(release,'synthetic-demo')
    p=release/'src/oversize.py'
    with p.open('wb') as f:f.truncate(r.MAX_FILE_BYTES+1)
    with pytest.raises(r.ReleaseError):r.build(release,'synthetic-demo')


def test_offline_cli_cannot_release_clinical_candidate():
    r=api();m=r.build(ROOT,'clinical-release')
    assert m['eligibility']=='blocked' and m['approvals']=='pending_accountable_human_reviews'
    assert m['configuration']['inference'] is False
    assert m['configuration']['network']=='disabled'
