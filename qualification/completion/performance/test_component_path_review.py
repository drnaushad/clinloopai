"""Implementation-review probes, distinct from independent frozen acceptance."""
import importlib.util,json,sys,hashlib
from pathlib import Path
from datetime import datetime,timezone
import pytest
sys.path.insert(0,str(Path(__file__).parent))
import component_store as m
from src.clinloop_engine.source_identity import SourceIdentity
S=SourceIdentity('component-path-review','research')
def fixture():return [{'resourceType':'Patient','id':'p','meta':{'versionId':'1'}},{'resourceType':'DiagnosticReport','id':'r','meta':{'versionId':'1'},'status':'final','subject':{'reference':'Patient/p'},'issued':'2026-01-01T00:00:00Z','conclusion':'Left breast mass A 12 mm. Biopsy of mass A recommended.'}]

def test_forged_manifest_cannot_read_unlisted_projection_path(tmp_path):
 root=tmp_path/'archive';generation=m.build_archive(root,fixture(),S,'p',as_of=datetime(2026,12,5,tzinfo=timezone.utc),expected_generation=None)
 directory=root/'generations'/generation;manifest=json.loads((directory/'manifest.json').read_bytes());row=manifest['rows'][0]
 outside=tmp_path/'outside.json';outside.write_bytes((directory/row['file']).read_bytes());row['file']=str(outside)
 raw=m.json_bytes(manifest);new=hashlib.sha256(raw).hexdigest();(directory/'manifest.json').write_bytes(raw);directory.rename(root/'generations'/new);(root/'HEAD').write_text(new+'\n')
 with pytest.raises(ValueError):m.Archive(root,S,'p').summary()
