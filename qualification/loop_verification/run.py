"""Replay the pinned adaptive protocol with a separate fresh cohort."""
import sys
from pathlib import Path
Q=Path(__file__).resolve().parent
A=Q.parent/'adaptive'
sys.path.insert(0,str(A))
import experiment as ex
import score

ex.Q=score.Q=Q
ex.__file__=str(Q/'run.py')
spec=ex.importlib.util.spec_from_file_location('fresh',Q/'reference/references.py')
ex.refs=ex.importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex.refs)

def hashes():
    paths=[*ex.R.joinpath('src').rglob('*.py'),*Q.joinpath('reference').glob('*'),
           Q/'acceptance.json',Q/'run.py',A/'experiment.py',A/'score.py',ex.R/'requirements.lock',
           *[ex.OLD/n for n in ['support.py','evaluate.py','bounded_process.py']]]
    return {str(p.relative_to(ex.R)):ex.sha(p.read_bytes()) for p in sorted(paths) if p.is_file()}

ex.hashes=hashes
protocol=Q/'protocol.json'
pin=Q/'protocol.sha256'
if __name__=='__main__':
    if sys.argv[1]=='--freeze':
        ex.freeze()
        pin.write_text(ex.sha(protocol.read_bytes())+'\n')
    else:
        assert pin.read_text().strip()==ex.sha(protocol.read_bytes())
        if sys.argv[1]=='--worker':ex.worker(sys.argv[2])
        elif sys.argv[1]=='--run':ex.run()
        elif sys.argv[1]=='--score':score.run()
        else:raise ValueError()
