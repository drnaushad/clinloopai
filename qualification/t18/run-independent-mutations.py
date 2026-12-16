"""Selected safety mutations on disposable copies only; no real credentials/network."""
from pathlib import Path
import shutil,subprocess,tempfile,json,hashlib
ROOT=Path(__file__).resolve().parent.parent/'clinloopai-phase1b-t18-20261203'
E=Path(__file__).resolve().parent
source=(ROOT/'src/clinloop_engine/authorization.py').read_text()
mutants=[
('deny-override',"and not any(g['effect']=='deny' for g in matches)","and True",'test_deny_overrides_team_and_direct_allow'),
('service-human-role',"require((state['accounts'][subject]['kind']=='service')==(role=='service'))","require(True)",'test_invalid_privilege_changes_are_atomic'),
('manager-clinical-bypass',"permitted=bool(valid and any(g['effect']=='allow' for g in matches)","permitted=bool(valid and (account['manager'] or any(g['effect']=='allow' for g in matches))",'test_absent_forged_claims_manager_and_unknown_action_deny'),
('revoked-session',"if digest(canonical([principal.subject.id,principal.session])) in state['revoked_sessions']:return None","if False:return None",'test_revocation_invalidates_previously_allowed_decision'),
('stale-cas',"require(type(expected_revision) is int and expected_revision==original_revision)","require(type(expected_revision) is int)",'test_stale_cas_rejects_without_partial_change'),
('integrity-not-rechecked',"require(self.verify_integrity())\n        row=", "require(True)\n        row=",'test_deleting_policy_audit_receipt_fails_integrity_and_authorization'),
('grant-expiry',"if grant['revoked'] or not grant['starts_at']<=now<grant['expires_at'] or grant['patient_id']", "if grant['revoked'] or grant['patient_id']",'test_grant_and_token_expiry_boundary_and_clock_rollback'),
('membership-expiry',"and member['starts_at']<=now<member['expires_at']:","and True:",'test_team_membership_expiry_and_revoke'),
('principal-provenance',"account=self._account(principal,state,now)","account=self._account(principal,state,now)",'test_copied_exact_principal_type_cannot_forge_manager_authority'),
]
results=[]
for name,old,new,test in mutants:
    scratch=Path(tempfile.mkdtemp(prefix='t18-mutant-'))
    try:
        for dirname in ('src','tests','data'):
            shutil.copytree(ROOT/dirname,scratch/dirname,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        if name=='principal-provenance':
            p=scratch/'src/clinloop_engine/principal_auth.py';raw=p.read_text();start=raw.index('    try:\n        with _issued_lock:',raw.index('def verified_principal'));end=raw.index('\nclass IdentityVerifier:',start)
            p.write_text(raw[:start]+"    return principal.config_digest==config.id and principal.institution==config.institution\n"+raw[end:])
        else:
            assert old in source,(name,old)
            (scratch/'src/clinloop_engine/authorization.py').write_text(source.replace(old,new,1))
        run=subprocess.run(['python','-m','pytest','tests/test_t18_independent_policy.py','-q','-k',test],cwd=scratch,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (E/('independent-mutant-'+name+'.txt')).write_text(run.stdout)
        killed=run.returncode==1 and 'failed' in run.stdout and 'ERROR collecting' not in run.stdout
        results.append({'mutation':name,'selected_test':test,'returncode':run.returncode,'killed':killed})
    finally:shutil.rmtree(scratch)
(E/'independent-mutations.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'results':results},indent=2)+'\n')
print(json.dumps(results,indent=2))
assert all(r['killed'] for r in results)
