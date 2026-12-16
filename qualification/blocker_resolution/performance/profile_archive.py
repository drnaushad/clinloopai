from pathlib import Path
import sys,cProfile,pstats,time,json
sys.path.insert(0,str(Path(__file__).parent))
import component_store as m
from src.clinloop_engine.source_identity import SourceIdentity
root=Path(sys.argv[1]); a=m.Archive(root,SourceIdentity('completion-component-scale-synthetic','offline-research'),'p')
p=cProfile.Profile();p.enable();start=time.perf_counter();a.summary(limit=100);seconds=time.perf_counter()-start;p.disable();p.dump_stats(sys.argv[2]+'.prof');pstats.Stats(p).sort_stats('cumtime').print_stats(25);print(json.dumps({'seconds':seconds}))
