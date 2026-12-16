"""Post-development deterministic replication; never modifies frozen references."""
from pathlib import Path
import sys,json,hashlib,runpy
R=Path(__file__).resolve().parents[3];Q=Path(__file__).resolve().parent
sys.path[:0]=[str(R),str(R/'qualification/completion_run')]
e=runpy.run_path(str(R/'qualification/completion_run/evaluate.py'))
from src.validation.reference_integrity import freeze_predictions,evaluate_reference
from src.clinloop_engine import target_intelligence as target
packet=json.loads((R/'qualification/completion_run/frozen-reference.json').read_text());manifest=json.loads((R/'qualification/completion_run/frozen-manifest.json').read_text())
assert e['digest'](packet)==manifest['packet_sha256']
predictions={}
for c in e['CASES']:
 rev=e['revision'](c);catalog=target.build_catalog(rev,profile='s04');report=target.reconcile(rev,catalog.id,profile='s04')
 predictions[c['id']]=e['rules'](c,report)
baseline=json.loads((R/'qualification/completion_run/baseline-predictions.json').read_text())['candidate-rules']
arms={'rules-only':predictions,'baseline187da6e-rules':baseline};commitment=freeze_predictions(arms,manifest)
result=evaluate_reference(packet,manifest,arms,commitment,partition='evaluation',reps=100,seed=20261205)
for name,data in [('candidate-predictions.json',arms),('candidate-commitment.json',commitment),('candidate-results.json',result)]:
 (Q/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
metrics=result['metrics']['arms']['rules-only']
print(json.dumps({'reference_hash':manifest['packet_sha256'],'metrics':metrics['metrics'],'counts':metrics['counts'],'denominators':metrics['denominators'],'processing_coverage':metrics['processing_coverage'],'candidate_contract':target.contract_digest(),'mode':'deterministic confirmatory replication; no inference; no heldout tuning'},indent=2))
