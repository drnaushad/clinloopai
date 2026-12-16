"""Independent deterministic TOCTOU differential probe; no app source edits."""
from pathlib import Path
import hashlib
import importlib.util
import os
import shutil
import sys
from unittest.mock import patch
import pytest
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'qualification/blocker_resolution/performance')]
from src.clinloop_engine.source_identity import SourceIdentity
S=SourceIdentity('independent-directory-swap','offline')
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
CANDIDATE=load('qualification/blocker_resolution/performance/component_store.py','candidate_directory_swap')
HISTORICAL=load('qualification/completion/performance/component_store.py','historical_directory_swap')

def run_swap(module,tmp_path,scope="generation"):
 directory=tmp_path/'container'/'generation';directory.mkdir(parents=True);(directory/'a').mkdir()
 for name in ['x','y']:(directory/'a'/name).write_bytes(b'fresh')
 (directory/'manifest.json').write_bytes(b'{}')
 manifest={'files':{f'a/{name}':hashlib.sha256(b'fresh').hexdigest() for name in ['x','y']}}
 replacement=tmp_path/'replacement';shutil.copytree(directory,replacement)
 (replacement/'a'/'y').write_bytes(b'fraud')
 original_digest=hashlib.file_digest;swapped=False
 def swap_after_first_digest(stream,algorithm):
  nonlocal swapped
  result=original_digest(stream,algorithm)
  if not swapped and os.readlink('/proc/self/fd/'+str(stream.fileno())).endswith('/a/x'):
   
   if scope=='generation':
    directory.rename(tmp_path/'detached-original');replacement.rename(directory)
   elif scope=='ancestor':
    alternate=tmp_path/'replacement-container';alternate.mkdir();replacement.rename(alternate/'generation')
    directory.parent.rename(tmp_path/'detached-ancestor');alternate.rename(directory.parent)
   else:
    (directory/'a').rename(tmp_path/'detached-child');(replacement/'a').rename(directory/'a')
   swapped=True
  return result
 archive=module.Archive(tmp_path/'root',S,'p')
 with patch.object(hashlib,'file_digest',side_effect=swap_after_first_digest):
  archive._verify(directory,manifest)
 assert (directory/'a'/'y').read_bytes()==b'fraud'
 return swapped

@pytest.mark.parametrize("scope",["generation","child","ancestor"])
def test_candidate_must_reject_replaced_current_generation(tmp_path,scope):
 # Fails on candidate: the opened descriptor hashes detached original bytes,
 # and the final safe(path) checks only symlinks rather than inode identity.
 with pytest.raises((ValueError,OSError)):
  run_swap(CANDIDATE,tmp_path,scope)

@pytest.mark.parametrize("scope",["generation","child","ancestor"])
def test_historical_rejects_same_directory_replacement(tmp_path,scope):
 with pytest.raises((ValueError,OSError)):
  run_swap(HISTORICAL,tmp_path,scope)
