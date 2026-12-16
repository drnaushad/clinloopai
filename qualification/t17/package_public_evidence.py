from pathlib import Path
import gzip,hashlib,json,shutil
E=Path(__file__).resolve().parent;R=E.parent/'clinloopai-phase1b-t17-20261203';Q=R/'qualification/t17'
Q.mkdir(parents=True,exist_ok=False);source_index=[];copied=[]
for p in sorted(E.rglob('*')):
 rel=p.relative_to(E)
 if any(part in {'private','__pycache__','.pytest_cache'} for part in rel.parts):continue
 if not p.is_file() or p.name in {'evidence-sha256.json','public-evidence-index.json'}:continue
 raw=p.read_bytes();source_index.append({'file':str(rel),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
 target=Q/rel
 if len(raw)>1024*1024:
  target=target.with_name(target.name+'.gz');raw=gzip.compress(raw,mtime=0)
 target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 copied.append({'file':str(target.relative_to(Q)),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'original_file':str(rel)})
(E/'evidence-sha256.json').write_text(json.dumps(source_index,indent=2)+'\n')
(Q/'original-evidence-index.json').write_text(json.dumps(source_index,indent=2)+'\n')
(Q/'public-evidence-index.json').write_text(json.dumps(copied,indent=2)+'\n')
(E/'public-evidence-index.json').write_text(json.dumps(copied,indent=2)+'\n')
print('Sealed public files',len(copied),'bytes',sum(x['bytes'] for x in copied),'private originals excluded')
