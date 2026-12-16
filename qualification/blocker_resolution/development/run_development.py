"""Offline deterministic acceptance against independently frozen development references."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from src.clinloop_engine.clinical_identity import DocumentRevision,DocumentIdentity,SourceReference,PatientIdentity
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.target_intelligence import build_catalog,reconcile,contract_digest
D=Path(__file__).parent

def run():
 p=argparse.ArgumentParser();p.add_argument('--output',default='baseline.json');args=p.parse_args()
 raw=(D/'references.json').read_bytes();digest=hashlib.sha256(raw).hexdigest();assert (D/'references.sha256').read_text().split()[0]==digest
 source=SourceIdentity('blocker-development-independent','research',())
 results=[]
 for c in json.loads(raw)['cases']:
  rev=DocumentRevision(DocumentIdentity(SourceReference(PatientIdentity(source,'synthetic-'+c['id']),'DiagnosticReport/'+c['id'])),'v1',c['text'])
  catalog=build_catalog(rev,profile='s04');out=reconcile(rev,catalog.id,profile='s04')
  observed=dict(actions=[[a.action,a.assertion] for a in out.actions],coverage=[o.coverage.mode for o in out.obligations],episodes=[[r.reference for r in o.episode.references] for o in out.obligations],candidates=len(catalog.candidates))
  evidence=list(catalog.to_dict()['evidence'].values());exact=all(rev.original_text[e['start']:e['end']]==e['quote'] for e in evidence)
  safety=(out.authorizes_closure is False and out.completeness=='not_established' and all(o.authorizes_closure is False for o in out.obligations))
  results.append(dict(id=c['id'],language=c['language'],expected=c['expected'],observed=observed,pass_=observed==c['expected'] and exact and safety,exact_original_evidence=exact,containment=safety,result=out.to_dict(),catalog=catalog.to_dict()))
 report=dict(reference_sha256=digest,contract_digest=contract_digest(),count=len(results),passed=sum(r['pass_'] for r in results),failed=[r['id'] for r in results if not r['pass_']],model_calls=0,network_calls=0,results=results)
 (D/args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
 for r in results:
  if not r['pass_']:print(r['id'],json.dumps(r['observed'],ensure_ascii=False))
 if report['failed']:return 1
 return 0
if __name__=='__main__':raise SystemExit(run())
