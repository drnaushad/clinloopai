"""Record checks without importing a clinical assessment or executing any model."""
from pathlib import Path
import hashlib,json,sys,xml.etree.ElementTree as ET
Q=Path(__file__).resolve().parent
R=Q.parents[1]
E=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(R))
from scripts.safety_release_check import source_digest
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def nums(x):
    if isinstance(x,dict):return {(k,*p):v for k,y in x.items() for p,v in nums(y).items()}
    if isinstance(x,list):return {(k,*p):v for k,y in enumerate(x) for p,v in nums(y).items()}
    return {():x} if type(x) in (int,float) else {}
def stats(p):
    t=list(ET.parse(p).getroot().iter('testcase'))
    return dict(cases=len(t),skips=sum(i.find('skipped') is not None for i in t),
                failures=sum(i.find('failure') is not None or i.find('error') is not None for i in t))
assert source_digest(R)==(E/'tested-source-sha256.txt').read_text().strip()
ref=nums(json.loads((R/'qualification/adaptive/verification/historical-benchmark/benchmark_results.json').read_text()))
assert ref==nums(json.loads((E/'accepted-historical-benchmark-results/benchmark_results.json').read_text()))
result=dict(clinical_use_authorized=False,source_sha256=source_digest(R),
    baseline=json.loads((Q/'acceptance.json').read_text()),historical_numeric_fields_equal=len(ref),
    locked=stats(E/'full-suite.xml'),host=stats(E/'host-supplement.xml'),
    external_evidence=E.name,external_sha256={p.name:sha(p) for p in sorted(E.iterdir()) if p.is_file()},
    files={str(p.relative_to(Q)):sha(p) for p in sorted(Q.rglob('*')) if p.is_file() and p!=Q/'receipt.json' and '__pycache__' not in p.parts})
print(result['locked'],result['host'])
(Q/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
