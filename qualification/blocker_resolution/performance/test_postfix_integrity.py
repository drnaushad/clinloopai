"""Supplemental post-fix whole-call integrity probes (not frozen RED tests)."""
from pathlib import Path
from datetime import datetime,timezone
import sys,json
import pytest
sys.path.insert(0,str(Path(__file__).parent))
import component_store as m
from src.clinloop_engine.source_identity import SourceIdentity
S=SourceIdentity('freshness-test','offline')
@pytest.fixture
def archive(tmp_path):
 rows=[{'resourceType':'Patient','id':'p','meta':{'versionId':'1'}},{'resourceType':'DiagnosticReport','id':'r','meta':{'versionId':'1'},'status':'final','subject':{'reference':'Patient/p'},'issued':'2026-11-01T00:00:00Z','conclusion':' '.join(f'Left breast mass {label} 12 mm. Biopsy of mass {label} recommended.' for label in 'ABCD')}]
 root=tmp_path/'archive';g=m.build_archive(root,rows,S,'p',as_of=datetime(2026,12,5,tzinfo=timezone.utc),expected_generation=None)
 directory=root/'generations'/g;manifest=json.loads((directory/'manifest.json').read_bytes())
 return m.Archive(root,S,'p'),directory/manifest['rows'][-1]['file']

def test_offpage_corruption_after_success_refused_on_same_instance(archive):
 a,offpage=archive;a.summary(limit=1);offpage.write_bytes(b'{}')
 with pytest.raises(ValueError):a.summary(limit=1)

def test_offpage_mutation_during_response_refused_by_fresh_postcheck(archive,monkeypatch):
 a,offpage=archive;a.summary(limit=1);original=m.wire
 def change_after_serialization(value):
  result=original(value);offpage.write_bytes(b'{}');return result
 monkeypatch.setattr(m,'wire',change_after_serialization)
 with pytest.raises(ValueError):a.summary(limit=1)
