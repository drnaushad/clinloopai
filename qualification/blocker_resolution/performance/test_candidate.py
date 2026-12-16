import importlib.util,sys,time,json,shutil,os
from pathlib import Path
import pytest
E=Path(__file__).parent
sys.path.insert(0,str(E))
import component_store as m
from src.clinloop_engine.source_identity import SourceIdentity
S=SourceIdentity('completion-component-scale-synthetic','offline-research')
ORIGINAL=E.parents[2].parent/'clinloopai-scientific-completion-20261205/qualification/completion/performance/component-scale-artifacts/10000'

def test_10k_fresh_whole_generation_page_within_frozen_budget():
 start=time.perf_counter();page=m.Archive(ORIGINAL,S,'p').summary(limit=100)
 elapsed=time.perf_counter()-start
 assert page['total']==10000 and len(page['items'])==100
 assert elapsed<=2,elapsed

@pytest.fixture
def tiny(tmp_path):
 d=tmp_path/'generation';d.mkdir();(d/'a').mkdir();(d/'a'/'x').write_bytes(b'fresh')
 manifest={'files':{'a/x':m.sha(d/'a'/'x')}};(d/'manifest.json').write_text('{}')
 return d,manifest,m.Archive(tmp_path/'root',S,'p')

def test_fresh_file_bytes_reverified_after_prior_success(tiny):
 d,v,a=tiny;a._verify(d,v);(d/'a'/'x').write_bytes(b'fraud')
 with pytest.raises(ValueError):a._verify(d,v)

@pytest.mark.parametrize('kind',['extra','missing','file_symlink','dir_symlink'])
def test_inventory_and_symlinks_fail_closed(tiny,kind,tmp_path):
 d,v,a=tiny
 if kind=='extra':(d/'extra').write_text('x')
 if kind=='missing':(d/'a'/'x').unlink()
 if kind=='file_symlink':
  (d/'a'/'x').unlink();(d/'a'/'x').symlink_to(d/'manifest.json')
 if kind=='dir_symlink':
  (d/'a'/'x').unlink();(d/'a').rmdir();(d/'a').symlink_to(tmp_path)
 with pytest.raises((ValueError,OSError)):a._verify(d,v)
