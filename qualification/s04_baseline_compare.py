"""Actual deterministic S03 baseline vs S04, identical frozen S05 endpoint."""
from pathlib import Path
import sys,json,subprocess,os
R=Path(__file__).resolve().parents[1];Q=R/'qualification/s05'
CODE=r'''
from pathlib import Path
import sys,json
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from src.clinloop_engine import target_intelligence as target
assert Path(target.__file__).resolve().is_relative_to(root.resolve())
sys.path.insert(0,sys.argv[2]);from cohort import CASES,revision,item
out={}
for c in CASES:
 rev=revision(c);catalog=target.build_catalog(rev);report=target.reconcile(rev,catalog.id);labels={f.mention.id:f.label for f in report.findings};items=[];evidence={}
 for o in report.obligations:
  ms=o.coverage.required_mentions;label=labels.get(ms[0].id) if len(ms)==1 else None;ep=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
  items.append(item(c,o.id,label,ep,o.action,o.deadline.due_at.isoformat() if o.deadline.due_at else None));s=o.recommendation;evidence[o.id]=[dict(document_id=c['id'],start=s.start,end=s.end,quote=s.quote)]
 out[c['id']]=dict(status='accepted',instances=items,evidence=evidence)
print(json.dumps(out,ensure_ascii=False))
'''
def run():
 baseline=R.parent/'clinloopai-scientific-s03-20261204';env={k:v for k,v in os.environ.items() if not k.startswith('CLINLOOP')};env['PYTHONDONTWRITEBYTECODE']='1'
 result=subprocess.run([sys.executable,'-B','-c',CODE,str(baseline),str(Q)],text=True,capture_output=True,env=env,cwd='/tmp',timeout=30);result.check_returncode();old=json.loads(result.stdout)
 sys.path.insert(0,str(R));from src.validation.reference_integrity import freeze_predictions,evaluate_reference
 packet=json.loads((Q/'reference-packet.json').read_text());manifest=json.loads((Q/'reference-manifest.json').read_text());candidate={}
 for split in ['development','evaluation']:candidate.update(json.loads((Q/'derived/qwen2.5_14b/opaque'/split/'predictions.json').read_text())['rules-only'])
 arms={'baseline-s03-rules':old,'candidate-s04-rules':candidate};results={}
 for split in ['development','evaluation']:
  ids={c['id'] for c in packet['cases'] if c['partition']==split};sub={name:{id:p for id,p in arm.items() if id in ids} for name,arm in arms.items()};commitment=freeze_predictions(sub,manifest);results[split]=evaluate_reference(packet,manifest,sub,commitment,partition=split,reps=100,seed=20261204)
 output=R/'qualification/autonomous';(output/'baseline-predictions.json').write_text(json.dumps(arms,ensure_ascii=False,indent=2)+'\n');(output/'baseline-comparison.json').write_text(json.dumps(dict(actual_deterministic_extraction=True,actual_model_inference=False,baseline_commit='fab2bc1f2f55cca5254a6e2663a13525b43642a5',endpoint='frozen S05 documentary instance endpoint; not historical S03 metric equivalence or clinical accuracy',results=results),ensure_ascii=False,indent=2)+'\n')
 for split,v in results.items():print(split,{a:x['metrics'] for a,x in v['metrics']['arms'].items()})
if __name__=='__main__':run()
