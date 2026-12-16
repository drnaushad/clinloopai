"""No fork from threaded hosts; serialization stays trusted in-process only."""
import threading,warnings
from tests.test_t16_independent_long_document import make
from src.clinloop_engine.long_document import process_document


def test_owned_runner_workers_do_not_fork_a_threaded_host():
    stopped=threading.Event();thread=threading.Thread(target=stopped.wait);thread.start()
    try:
        env,rev=make('SYNTHETIC source.')
        def runner(chunk):
            import multiprocessing
            assert multiprocessing.get_start_method()!='fork'
            return {'done':True,'done_reason':'stop','items':[],'abstain':False}
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter('always');result=process_document(env,rev,runner=runner).to_dict()
        assert result['status']=='complete'
        assert not [w for w in captured if 'fork' in str(w.message).lower()]
    finally:stopped.set();thread.join(timeout=1)


def test_worker_checkpoint_change_is_detected_inside_owned_process():
    class Model:
        def __init__(self):self.digest='a'*64
        def checkpoint_identity(self):return {'model':'synthetic','digest':self.digest}
        def __call__(self,chunk):
            self.digest='b'*64
            return {'done':True,'done_reason':'stop','items':[],'abstain':False}
    env,rev=make('SYNTHETIC source.');cache={}
    result=process_document(env,rev,runner=Model(),cache=cache).to_dict()
    assert result['status']=='failed' and not cache
