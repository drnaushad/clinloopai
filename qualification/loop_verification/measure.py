"""Summarize actual generator usage separately from T12 scorer acceptance."""
from pathlib import Path
from statistics import median
from collections import Counter
import json
Q=Path(__file__).resolve().parent
def read(name):return json.loads((Q/(name+'.json')).read_text())
ledger=read('execution-ledger')
coverage=read('pipeline-coverage')
result=dict(seconds=ledger['total_seconds'],clinical_use_authorized=False,
            strict_complete=sum(c['combined_inference_complete'] for c in coverage),
            verified_graphs=sum(c['graph_verified'] for c in coverage),
            codepoints={k:sum(c[k] for c in coverage) for k in
                        ('total_codepoints','semantically_complete_codepoints','model_covered_codepoints')})
for split,arm in [('development','candidate'),('evaluation','baseline'),('evaluation','candidate')]:
    cells=[c for c in ledger['cells'] if c['arm']==arm and c['split']==split]
    actual=[c for c in cells if c['actual_inference']]
    result[split+'-'+arm]=dict(actual=len(actual),cells=len(cells),status=Counter(c['status'] for c in cells),
        input_tokens=sum(c['prompt_tokens'] for c in actual),output_tokens=sum(c['output_tokens'] for c in actual),
        median_seconds=median(c['latency_seconds'] for c in actual),
        max_observed_device_MiB=max(int(c['gpu_after_MiB']) for c in actual if c.get('gpu_after_MiB')))
result['arms']={}
for arm,a in read('scientific-results')['metrics']['arms'].items():
    if arm.startswith('baseline'):continue
    result['arms'][arm]=dict(**a['metrics'],**a['counts'],processing=a['processing_coverage'])
(Q/'measurements.json').write_text(json.dumps(result,indent=2)+'\n')
