"""Network-free regression checks before any replication submission."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
Q=Path(__file__).resolve().parent
sys.path.insert(0,str(Q))
import inference
from bounded_process import execute

class HarnessTests(unittest.TestCase):
 def test_replication_preserves_cells_and_payloads(self):
  old=json.loads((inference.R/'qualification/completion_run/protocol.json').read_text())
  captured={}
  with tempfile.TemporaryDirectory() as td,patch.object(inference,'Q',Path(td)),patch.object(inference,'hashes',return_value={}),patch.object(inference,'save',side_effect=lambda p,v:captured.update(v)):
   inference.freeze()
  self.assertEqual(captured['cells'],old['cells'])
  self.assertEqual(captured['models'],old['models'])
  self.assertEqual((captured['per_call_seconds'],captured['per_model_seconds'],captured['total_seconds']),(120,300,1200))
  self.assertEqual(captured['retries'],0)
  self.assertEqual(len(captured['cells']),48)
 def test_owned_timeout_retains_unknown_server_state(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)
   r=execute([sys.executable,'-c','import time; time.sleep(2)'],timeout=.04,stdout_path=p/'stdout',stderr_path=p/'stderr')
   self.assertTrue(r['timed_out'])
   self.assertTrue(r['server_execution_unknown'])
   self.assertTrue(r['stop_all_remaining_requests'])
 def test_reference_bytes_unchanged(self):
  for n in ['reference-packet-independent.json','frozen-reference.json','frozen-manifest.json']:
   self.assertEqual((Q/n).read_bytes(),(inference.R/'qualification/completion_run'/n).read_bytes())

if __name__=='__main__': unittest.main()
