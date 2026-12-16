"""Offline bulk audit only. Publish no data until both archive checks pass."""
from pathlib import Path
import sys,time,json,resource,hashlib
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R),str(R/'tests'),str(R/'qualification/completion/performance')]
import component_store as m
from src.clinloop_engine.source_identity import SourceIdentity
root=Path(sys.argv[1])
source=SourceIdentity('completion-component-scale-synthetic','offline-research')
a=m.Archive(root,source,'p')
start=time.monotonic()
with m.locked(root):
    gen,directory,manifest=a._load()
    stats={'generation':gen,'load_seconds':time.monotonic()-start,'cumulative_seconds':{}}
    ids=set()
    for i,row in enumerate(manifest['rows'],1):
        raw=(directory/row['file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==manifest['files'][row['file']]
        item=json.loads(raw)
        assert item['obligation_id']==row['obligation_id'] and item['latest_snapshot_id']==row['snapshot_id']
        ids.add(item['obligation_id'])
        if i in (100,1000,10000):stats['cumulative_seconds'][i]=time.monotonic()-start
    assert len(ids)==10000
    a._verify(directory,manifest)
    assert gen==m.head(root)
    stats.update(total_seconds=time.monotonic()-start,unique=len(ids),peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print(json.dumps(stats,indent=2))
