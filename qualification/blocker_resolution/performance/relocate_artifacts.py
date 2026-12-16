"""Post-benchmark, no-overwrite atomic move; full external byte/metadata evidence."""
from pathlib import Path
import os,sys,json,hashlib,stat,time
E=Path(__file__).absolute().parent
source=E/'artifacts';destination=Path(sys.argv[1]).absolute()
assert source.is_dir() and not destination.exists()
assert (E/'build_final.json').is_file() and (E/'final-reader.json').is_file()
build_outcome=json.loads((E/'build_final.json').read_text());reader_outcome=json.loads((E/'final-reader.json').read_text())
assert not any(x.is_symlink() for x in (source,*source.parents,destination.parent,*destination.parent.parents))
def inventory(root):
 result={};flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME
 def visit(fd,prefix):
  info=os.fstat(fd);result[prefix or '.']={'kind':'directory','dev':info.st_dev,'ino':info.st_ino,'mode':info.st_mode,'uid':info.st_uid,'gid':info.st_gid,'atime_ns':info.st_atime_ns,'mtime_ns':info.st_mtime_ns,'ctime_ns':info.st_ctime_ns,'size':info.st_size}
  for name in sorted(os.listdir(fd)):
   key=prefix+name;info=os.stat(name,dir_fd=fd,follow_symlinks=False)
   if stat.S_ISDIR(info.st_mode):
    child=os.open(name,flags|os.O_DIRECTORY,dir_fd=fd)
    try:visit(child,key+'/')
    finally:os.close(child)
   else:
    assert stat.S_ISREG(info.st_mode)
    with os.fdopen(os.open(name,flags,dir_fd=fd),'rb') as stream:
     h=hashlib.file_digest(stream,'sha256').hexdigest()
    result[key]={'kind':'file','dev':info.st_dev,'ino':info.st_ino,'mode':info.st_mode,'uid':info.st_uid,'gid':info.st_gid,'atime_ns':info.st_atime_ns,'mtime_ns':info.st_mtime_ns,'ctime_ns':info.st_ctime_ns,'size':info.st_size,'sha256':h}
 fd=os.open(root,flags|os.O_DIRECTORY)
 try:visit(fd,'')
 finally:os.close(fd)
 return result
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()
before=inventory(source);destination.parent.mkdir(parents=True,exist_ok=True)
assert source.stat().st_dev==destination.parent.stat().st_dev,'Atomic same-filesystem rename required'
assert not destination.exists();os.rename(source,destination)
after=inventory(destination)
root_ctime={'before':before['.']['ctime_ns'],'after':after['.']['ctime_ns']}
normalized_before=json.loads(json.dumps(before));normalized_after=json.loads(json.dumps(after))
normalized_before['.'].pop('ctime_ns');normalized_after['.'].pop('ctime_ns')
assert normalized_before==normalized_after,'Unexpected metadata or byte change'
external_inventory=destination.parent/'performance-artifacts-relocation-inventory.json';assert not external_inventory.exists()
external_inventory.write_text(json.dumps({'before':before,'after':after},indent=2)+'\n')
receipt={'build_outcome':build_outcome.get('status'),'reader_outcome':reader_outcome.get('status'),'schema':'clinloop.blocker.performance-artifact-relocation.v1','source':str(source),'destination':str(destination),'method':'same-filesystem atomic os.rename; no copy, deletion, overwrite or symlink','all_bytes_and_file_metadata_preserved':True,'root_directory_ctime_rename_transition_ns':root_ctime,'normalized_complete_inventory_sha256':hashlib.sha256(canonical(normalized_before)).hexdigest(),'external_complete_inventory':str(external_inventory),'external_complete_inventory_sha256':hashlib.sha256(external_inventory.read_bytes()).hexdigest(),'files':sum(v['kind']=='file' for v in after.values()),'directories':sum(v['kind']=='directory' for v in after.values()),'bytes':sum(v['size'] for v in after.values() if v['kind']=='file'),'atime_preservation':'O_NOATIME directory enumeration and file hash reads','original_historical_archive_moved':False}
(E/'relocation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
