"""No model is called: exercise the actual owned-process wall-clock boundary."""
from pathlib import Path
import sys,importlib.util
spec=importlib.util.spec_from_file_location('bounded',Path(__file__).resolve().parents[1]/'qualification/continuous/bounded_process.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def test_owned_worker_timeout_preserves_partial_output_and_stops_future_calls(tmp_path):
 result=module.execute([sys.executable,'-u','-c',"import time; print('PARTIAL_SYNTHETIC'); time.sleep(30)"],timeout=.5,stdout_path=tmp_path/'out',stderr_path=tmp_path/'err')
 assert result['timed_out'] and result['server_execution_unknown'] and result['stop_all_remaining_requests']
 assert 'PARTIAL_SYNTHETIC' in (tmp_path/'out').read_text() and result['wall_seconds']<5

def test_successful_worker_is_not_marked_as_inference_or_timeout(tmp_path):
 result=module.execute([sys.executable,'-c',"print('DONE')"],timeout=5,stdout_path=tmp_path/'out',stderr_path=tmp_path/'err')
 assert result['exit']==0 and not result['timed_out'] and 'actual_inference' not in result
