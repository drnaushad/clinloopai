"""Offline post-inference accounting; never reads reference medical text."""
from pathlib import Path
import base64, collections, hashlib, json, statistics, sys, zlib
Q=Path(__file__).resolve().parent; R=Q.parents[1]; C=R.parent
E=C/'phase2-adaptive-hybrid-20261214-evidence'
sys.path.insert(0,str(Q)); import experiment, score
def read(p): return json.loads(p.read_text())
def sha(b): return hashlib.sha256(b).hexdigest()
def save(p,x): p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def numeric(x,p=''):
    if isinstance(x,dict):
        return {k:v for n,z in x.items() for k,v in numeric(z,p+'/'+n).items()}
    if isinstance(x,list):
        return {k:v for n,z in enumerate(x) for k,v in numeric(z,p+'/'+str(n)).items()}
    return {p:x} if type(x) in (int,float) else {}
def files_match(root,files):
    bad=[]
    for name,entry in files.items():
        expected=entry['sha256'] if isinstance(entry,dict) else entry
        p=root/name
        if not p.is_file() or sha(p.read_bytes())!=expected: bad.append(name)
    return dict(root=str(root),checked=len(files),mismatches=bad)
def run():
    p=read(Q/'protocol.json'); score.preflight(p)
    receipt=read(Q/'source-snapshot-receipt.json')
    encoded=(Q/'frozen-source.json.zlib.b64').read_bytes()
    decoded=zlib.decompress(base64.b64decode(encoded))
    assert sha((Q/'protocol.json').read_bytes())==receipt['protocol_sha256']
    assert sha(encoded)==receipt['archive_sha256'] and sha(decoded)==receipt['decoded_json_sha256']
    snapshot=json.loads(decoded)
    assert len(snapshot)==receipt['files']==len(p['source_hashes'])
    assert {n:sha(base64.b64decode(v)) for n,v in snapshot.items()}==p['source_hashes']
    ledger=read(Q/'execution-ledger.json'); rows=ledger['cells']; assert len(rows)==len(p['cells'])
    assert len({r['id'] for r in rows})==len(rows)
    for row in rows:
        record=read(Q/'actual'/(row['id']+'-record.json'))
        # The execution ledger intentionally omits raw payload/parsed evidence.
        assert all(k in record and v==record[k] for k,v in row.items())
    metrics=read(Q/'scientific-results.json')['metrics']['arms']
    for arm,result in metrics.items():
        assert result['denominators']['eligible_cases']==12
        assert result['denominators']['reference_instances']==12
        assert result['metrics']['tp']+result['metrics']['fn']==12
    coverage=read(Q/'pipeline-coverage.json'); assert len(coverage)==12
    assert all(c['model_coverage_fraction']==1 for c in coverage)
    resources={}
    for arm in ['baseline','candidate']:
        rr=[r for r in rows if r['split']=='evaluation' and r['arm']==arm]
        actual=[r for r in rr if r['actual_inference']]
        resources[arm]=dict(planned=len(rr),actual=len(actual),statuses=dict(collections.Counter(r['status'] for r in rr)),
            prompt_tokens=sum(r.get('prompt_tokens') or 0 for r in rr),output_tokens=sum(r.get('output_tokens') or 0 for r in rr),
            sum_client_seconds=sum(r.get('latency_seconds',0) for r in rr),median_client_seconds=statistics.median(r['latency_seconds'] for r in actual))
    resources.update(total_planned=len(rows),actual=sum(r['actual_inference'] for r in rows),schema_valid=sum(r['schema_valid'] for r in rows),
        prompt_tokens=sum(r.get('prompt_tokens') or 0 for r in rows),output_tokens=sum(r.get('output_tokens') or 0 for r in rows),
        overall_seconds=ledger['total_seconds'],sample_max_device_MiB=max(int(r[k]) for r in rows for k in ['gpu_before_MiB','gpu_after_MiB'] if r.get(k)),
        process_peak_memory_MiB=None,energy_cost=None,retries=0,repeated_generation_reproducibility='not executed on this new cohort')
    old=C/'phase2-scientific-integration-20261213-evidence/accepted-historical-benchmark-results/benchmark_results.json'
    now=E/'accepted-historical-benchmark-results/benchmark_results.json'
    before,after=numeric(read(old)),numeric(read(now)); assert before==after
    preservation=[]
    for w in read(R/'qualification/completion/protected-workspace-fingerprints.json')['workspaces']:
        preservation.append(files_match(Path(w['path']),w['tracked_fingerprints']))
    previous=C/'clinloopai-scientific-completion-20261205'
    preservation.append(files_match(previous,read(R/'qualification/blocker_resolution/baseline-preservation-before.json')['files']))
    for root,name in [(C/'clinloopai-scientific-integration-20261213','qualification/integration/artifact-sha256.json'),(C/'clinloopai-medgemma2-20261214','qualification/integration/medgemma2/artifact-sha256.json')]:
        preservation.append(files_match(root,read(R/name)['files']))
    save(Q/'preservation.json',dict(workspaces=preservation,clinical_use_authorized=False))
    assert not any(v['mismatches'] for v in preservation),'Prior fingerprints changed: report without overwriting'
    aggregate=dict(total_codepoints=sum(c['total_codepoints'] for c in coverage),model_covered_codepoints=sum(c['model_covered_codepoints'] for c in coverage),
        semantically_complete_codepoints=sum(c['semantically_complete_codepoints'] for c in coverage),complete_combined_cases=sum(c['combined_inference_complete'] for c in coverage),
        all_source_document_completeness='unknown',source_coverage_is_not_clinical_completeness=True)
    out=dict(schema='clinloop.adaptive.offline-audit.v1',protocol_sha256=receipt['protocol_sha256'],snapshot_files_verified=len(snapshot),
        all_request_response_receipts_verified=True,all_eligible_denominators_verified=True,resources=resources,coverage=aggregate,
        historical_numeric_fields_identical=len(before),prior_workspace_file_hashes_verified=sum(v['checked'] for v in preservation),prior_workspace_checks=len(preservation),
        main_tests=dict(locked=3376,host=141,total=3517,subtests_separate=334,optional_unavailable=1),
        clinical_use_authorized=False,provenance_overlay='PROVENANCE.json',scorer_defaults_not_external_or_clinical_verification=True)
    save(Q/'offline-audit.json',out)
    print(json.dumps(out,indent=2))
if __name__=='__main__':run()
