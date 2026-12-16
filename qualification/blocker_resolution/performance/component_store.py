"""Offline synthetic archive prototype; no application adapter or authorization.

Every generation contains actual independently bounded T07/T08/T09 components.
Sealed projections are data, never authority. Fresh whole-generation file checks
precede and follow every page/evidence read. Only initial report-only input is
accepted; there are no mutable workflows, actions, or clinical lifecycle APIs.
"""
from pathlib import Path,PurePosixPath
from contextlib import contextmanager
import base64,fcntl,hashlib,json,os,re,shutil,stat,tempfile,uuid
import component_plan as planner
from src.clinloop_engine.coverage_context import canonical_json,digest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.clinical_identity import SourceReference,PatientIdentity
from src.clinloop_engine.target_intelligence import REF
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.research_worklist import ResearchWorklist,wire

# Eligibility only: no clinical extraction, normalization, or decision is done
# here. Every accepted source byte still enters the unchanged typed pipeline.
_INITIAL_REPORT=re.compile(
 r'(?:Left|Right) breast mass (?P<label>[A-Za-z][A-Za-z0-9-]*) '
 r'(?:measures )?[0-9]+(?:\.[0-9]+)? mm\.\s+'
 r'(?:Core biopsy|Biopsy) of mass (?P=label) (?:is )?recommended'
 r'(?:\.\s*|;\s*(?:BodyStructure|Specimen|ServiceRequest|Encounter|EpisodeOfCare)/'
 r'[A-Za-z0-9.-]{1,64};\s*\.\s*)',re.I|re.ASCII)

class ArchiveError(ValueError):
 def __init__(self):super().__init__('Offline archive requires reconciliation')
def require(ok):
 if not ok:raise ArchiveError()
def sha(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def safe(path):
 path=Path(path).absolute()
 require(not any(p.is_symlink() for p in (path,*path.parents)))
 return path
def sync_dir(path):
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def write(path,value):
 with open(path,'xb') as f:f.write(value);f.flush();os.fsync(f.fileno())
def json_bytes(value):return canonical_json(value).encode('utf8')
@contextmanager
def locked(root,exclusive=False):
 root=safe(root);root.mkdir(parents=True,exist_ok=True);safe(root/'.lock')
 fd=os.open(root/'.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:
  require(stat.S_ISREG(os.fstat(fd).st_mode));fcntl.flock(fd,fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
  yield
 finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
def head(root):
 path=safe(root/'HEAD')
 if not path.exists():return None
 require(path.is_file() and path.stat().st_size<=65)
 value=path.read_text();require(re.fullmatch('[0-9a-f]{64}\\n?',value) is not None)
 return value.strip()
def documentary_scope(plan,source,patient):
 seen={};identity=PatientIdentity(source,patient)
 allowed={'BodyStructure','Specimen','ServiceRequest','Encounter','EpisodeOfCare'}
 for index,component in enumerate(plan['components']):
  for resource in component['resources']:
   if resource['resourceType']=='Patient':continue
   text=resource['conclusion']
   require(not re.search(r'\b(?:completed|performed|underwent|amended|corrected|cancelled|canceled|retracted|history|previously)\b',text,re.I))
   position=0
   while position<len(text):
    match=_INITIAL_REPORT.match(text,position)
    require(match is not None and match.end()>position);position=match.end()
   # Initial-only scope rejects ambiguous terminal punctuation: a legal FHIR
   # identifier can end in a period. No positive alias is inferred by trimming.
   for token in re.findall(r'\b[A-Za-z][A-Za-z0-9]*/[^\s,;]*',text):
    require(not token.endswith('.'))
    raw=token
    require(re.fullmatch(r'(?:BodyStructure|Specimen|ServiceRequest|Encounter|EpisodeOfCare)/[A-Za-z0-9.-]{1,64}',raw) is not None)
   for match in REF.finditer(text):
    require(not match[0].endswith('.'))
    reference=SourceReference(identity,match[0])
    require(reference.resource_type in allowed)
    logical=reference.logical_reference
    require(logical not in seen or seen[logical]==index);seen[logical]=index

def build_archive(root,resources,source,patient,*,as_of,expected_generation):
 require(type(source) is SourceIdentity)
 # Detach caller-owned containers before any validation, hashing or staging.
 resources=json.loads(canonical_json(resources));old_ids=set();old_components=set()
 plan=planner.plan(resources,source,patient)
 root=safe(root);root.mkdir(parents=True,exist_ok=True);generations=safe(root/'generations');generations.mkdir(exist_ok=True)
 with locked(root,True):
  require(head(root)==expected_generation)
  if expected_generation is not None:
   previous,directory,old=Archive(root,source,patient)._load()
   require(previous==expected_generation and old['as_of']==as_of.isoformat())
   before=json.loads((directory/'original-source.json').read_bytes())
   # Appends cannot retract, revise, replace, or silently retire old evidence.
   require({canonical_json(r) for r in before}<={canonical_json(r) for r in resources})
   old_ids={r['obligation_id'] for r in old['rows']}
   old_components={(c['source_sha256'],c['snapshot_id'],c['snapshot_sha256']) for c in old['components']}
   before_values={canonical_json(r) for r in before}
   additional=[r for r in resources if canonical_json(r) not in before_values]
   if not additional:return previous
   patient_resource=next(r for r in resources if r['resourceType']=='Patient')
   new_plan=planner.plan([patient_resource]+additional,source,patient)
   preserved=[{'resources':json.loads((directory/c['source_file']).read_bytes())} for c in old['components']]
   plan={'components':preserved+new_plan['components']}
 require(len(plan['components'])<=planner.MAX_COMPONENTS)
 documentary_scope(plan,source,patient)
 stage=Path(tempfile.mkdtemp(prefix='.stage-',dir=root));published=False
 try:
  write(stage/'original-source.json',json_bytes(resources))
  components=[];rows=[];global_ids=set();global_refs={}
  for index,component in enumerate(plan['components']):
   relative=f'components/{index:03d}';directory=stage/relative;directory.mkdir(parents=True)
   write(directory/'source.json',json_bytes(component['resources']))
   bundle={'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in component['resources']]}
   snapshot=analyse_snapshot(bundle,source,patient,as_of=as_of,extraction_profile='s04');data=snapshot.to_dict()
   for node in data['graph']['nodes']:
    if node['kind']=='SourceReference':
     reference=SourceReference(PatientIdentity(source,patient),node['data']['reference'])
     if reference.resource_type!='Patient':
      logical=reference.logical_reference;require(logical not in global_refs or global_refs[logical]==index);global_refs[logical]=index
   seed=directory/'original.db';legacy=LoopStore(str(seed),source_identity=source);legacy._db.close()
   db=directory/'archive.db';migrate_copy(seed,db,source);store=ResearchInstanceStore(str(db),source)
   try:
    sid=store.ingest(snapshot,expected_head=None);require(store.load(patient)==data and store.verify_integrity())
    w=ResearchWorklist(store);cursor=None;items=[]
    while True:
     page=w.summary(patient,cursor=cursor,limit=100);items.extend(page['items']);cursor=page['next_cursor']
     if cursor is None:break
    require(len(items)==len(data['detector']['rows']))
    (directory/'rows').mkdir()
    for item in items:
     oid=item['obligation_id'];require(oid not in global_ids and item['coverage_status']!='supported');global_ids.add(oid)
     row_file=f'{relative}/rows/{digest(oid)}.json';write(stage/row_file,json_bytes(item))
     rows.append({'obligation_id':oid,'component':relative,'snapshot_id':sid,'file':row_file})
    components.append({'directory':relative,'database':relative+'/archive.db','snapshot_id':sid,'obligation_ids':sorted(i['obligation_id'] for i in items),'snapshot_sha256':hashlib.sha256(snapshot.dumps().encode()).hexdigest(),'source_sha256':digest(canonical_json(component['resources'])),'source_file':relative+'/source.json'})
    store._db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
   finally:store.close()
  require(len(rows)<=10000 and old_ids<=global_ids)
  require(old_components<={(c['source_sha256'],c['snapshot_id'],c['snapshot_sha256']) for c in components})
  files={}
  for directory,dirs,names in os.walk(stage):
   for name in names:
    path=safe(Path(directory)/name);require(path.is_file());files[path.relative_to(stage).as_posix()]=sha(path)
  manifest={'schema':'clinloop.completion.component-generation.v1','source':source.descriptor(),'patient_id':patient,'as_of':as_of.isoformat(),'previous_generation':expected_generation,'components':components,'rows':sorted(rows,key=lambda r:r['obligation_id']),'files':dict(sorted(files.items())),'clinical_use_authorized':False,'authorizes_closure':False,'profile':'s04','original_source_sha256':files['original-source.json']}
  raw=json_bytes(manifest);generation=hashlib.sha256(raw).hexdigest();write(stage/'manifest.json',raw)
  for directory,dirs,names in os.walk(stage,topdown=False):sync_dir(directory)
  with locked(root,True):
   require(head(root)==expected_generation)
   destination=generations/generation;require(not destination.exists());os.replace(stage,destination);published=True;sync_dir(generations)
   pending=root/('.head-'+uuid.uuid4().hex)
   try:write(pending,(generation+'\n').encode());os.replace(pending,root/'HEAD');sync_dir(root)
   finally:
    if pending.exists():pending.unlink()
  return generation
 except (OSError,TypeError,KeyError,json.JSONDecodeError) as e:raise ArchiveError() from None
 finally:
  if not published and stage.exists():shutil.rmtree(stage)

class Archive:
 def __init__(self,root,source,patient):
  require(type(source) is SourceIdentity);self.root=safe(root);self.source=source;self.patient=patient
 def _load(self):
  generation=head(self.root);require(generation is not None)
  directory=safe(self.root/'generations'/generation);require(directory.is_dir())
  path=safe(directory/'manifest.json');require(path.is_file() and path.stat().st_size<=16000000)
  raw=path.read_bytes();require(hashlib.sha256(raw).hexdigest()==generation);manifest=json.loads(raw)
  require(manifest['source']==self.source.descriptor() and manifest['patient_id']==self.patient and manifest['clinical_use_authorized'] is False and manifest['authorizes_closure'] is False)
  require(manifest['schema']=='clinloop.completion.component-generation.v1' and manifest['profile']=='s04')
  require(isinstance(manifest['components'],list) and 1<=len(manifest['components'])<=planner.MAX_COMPONENTS)
  require(isinstance(manifest['rows'],list) and len(manifest['rows'])<=10000)
  components={c['directory']:c for c in manifest['components']}
  require(len(components)==len(manifest['components']))
  for name,c in components.items():
   require(re.fullmatch(r'components/[0-9]{3}',name) is not None)
   require(c['database']==name+'/archive.db' and c['database'] in manifest['files'])
   require(c['source_file']==name+'/source.json' and c['source_file'] in manifest['files'])
   require(manifest['files'][c['source_file']]==c['source_sha256'])
  ids=[];members={name:[] for name in components}
  for row in manifest['rows']:
   name=row['component'];require(name in components)
   require(isinstance(row['obligation_id'],str) and row['file']==name+'/rows/'+digest(row['obligation_id'])+'.json' and row['file'] in manifest['files'])
   require(row['snapshot_id']==components[name]['snapshot_id'])
   ids.append(row['obligation_id']);members[name].append(row['obligation_id'])
  require(ids==sorted(set(ids)))
  for name,c in components.items():require(members[name]==c['obligation_ids'])
  require(manifest['original_source_sha256']==manifest['files']['original-source.json'])
  self._verify(directory,manifest)
  return generation,directory,manifest
 def _verify(self,directory,manifest):
  # Each call walks and hashes every file afresh. Directory descriptors pin
  # ancestors; O_NOFOLLOW forbids symlink traversal without repeatedly lstat'ing
  # every ancestor of every file. No descriptor or checksum survives this call.
  directory=safe(directory);actual=set();expected=manifest['files'];identities={}
  def identity(info):
   require(stat.S_ISDIR(info.st_mode));return (info.st_dev,info.st_ino)
  # Bind the opened tree to its live absolute path, including every ancestor.
  for path in (directory,*directory.parents):identities[path]=identity(os.stat(path,follow_symlinks=False))
  for relative in expected:
   parts=PurePosixPath(relative);require(not parts.is_absolute() and '..' not in parts.parts and parts.as_posix()==relative)
  def visit(fd,prefix):
   for name in os.listdir(fd):
    relative=prefix+name;info=os.stat(name,dir_fd=fd,follow_symlinks=False)
    if stat.S_ISDIR(info.st_mode):
     child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
     try:
      opened=identity(os.fstat(child));require(opened==identity(info));identities[directory/relative]=opened
      visit(child,relative+'/')
     finally:os.close(child)
    else:
     require(stat.S_ISREG(info.st_mode));actual.add(relative)
     require(relative in expected or relative=='manifest.json')
     file=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
     with os.fdopen(file,'rb') as stream:
      require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode))
      checksum=hashlib.file_digest(stream,'sha256').hexdigest()
     if relative in expected:require(checksum==expected[relative])
  fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
  try:
   require(identity(os.fstat(fd))==identities[directory]);visit(fd,'')
   # A renamed/detached descriptor must never validate a replacement path.
   for path,opened in identities.items():require(identity(os.stat(path,follow_symlinks=False))==opened)
  finally:os.close(fd)
  require(actual==set(expected)|{'manifest.json'});safe(directory)
 def summary(self,*,cursor=None,limit=10):
  require(type(limit) is int and 1<=limit<=100)
  with locked(self.root):
   generation,directory,manifest=self._load();binding=[generation,self.source.key,self.patient,limit];offset=0
   if cursor is not None:
    require(isinstance(cursor,str) and len(cursor)<2048)
    try:
     token=json.loads(base64.b64decode(cursor,validate=True));offset=token['offset']
     require(set(token)=={'binding','offset','checksum'} and token['binding']==binding and type(offset) is int and 0<offset<len(manifest['rows']) and token['checksum']==digest(canonical_json([binding,offset])))
    except (ValueError,TypeError,KeyError):raise ArchiveError() from None
   selected=manifest['rows'][offset:offset+limit];items=[]
   for row in selected:
    item=json.loads((directory/row['file']).read_bytes());require(item['obligation_id']==row['obligation_id'] and item['latest_snapshot_id']==row['snapshot_id']);items.append(item)
   next_at=offset+len(items);token=None if next_at>=len(manifest['rows']) else base64.b64encode(json_bytes({'binding':binding,'offset':next_at,'checksum':digest(canonical_json([binding,next_at]))})).decode()
   result={'schema':'clinloop.completion.aggregate.v1','patient_id':self.patient,'patient_identity':PatientIdentity(self.source,self.patient).id,'source_namespace':self.source.key,'view_id':generation,'total':len(manifest['rows']),'items':items,'next_cursor':token,'clinical_use_authorized':False,'authorizes_closure':False}
   wire(result);self._verify(directory,manifest);require(head(self.root)==generation);return result
 def evidence(self,obligation_id,*,snapshot_id,offset=0,limit=48000):
  with locked(self.root):
   generation,directory,manifest=self._load();found=[r for r in manifest['rows'] if r['obligation_id']==obligation_id and r['snapshot_id']==snapshot_id];require(len(found)==1)
   component=next(c for c in manifest['components'] if c['directory']==found[0]['component'])
   store=ResearchInstanceStore(str(directory/component['database']),self.source)
   try:result=ResearchWorklist(store).evidence(self.patient,obligation_id,snapshot_id=snapshot_id,offset=offset,limit=limit)
   finally:store.close()
   self._verify(directory,manifest);require(head(self.root)==generation);return result
