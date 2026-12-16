"""Disposable targeted mutation checks; never edits active workspace sources."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile
root=Path.cwd(); out=root.parent/'phase1b-t17-20261203-evidence'
mutations=[
 ('journal-receipts-unbound-from-audit','source_lifecycle.py',"require({row[0] for row in store._db.execute('SELECT digest FROM t17_batches')}==set(audits))","pass  # mutation: erase audited receipt index",['tests/test_t17_independent_journal_presence.py::test_erased_journal_receipt_index_cannot_erase_audited_history']),
 ('all-journal-tables-lost-is-clean','source_lifecycle.py',"if not tables:return not audits","if not tables:return True",['tests/test_t17_independent_journal_presence.py::test_all_journal_tables_absent_cannot_hide_audited_reconciliation']),
 ('missing-journal-head-accepted','source_lifecycle.py',"require(actual=={key:patient for key,patient in terminal.items() if key not in parents})","pass  # mutation: accept deleted journal heads",['tests/test_t17_journal_integrity.py']),
 ('partial-acquisition-can-support','research_pipeline.py',"if not source_complete:candidates=();","if False:candidates=();",['tests/test_t17_document_status.py::test_incomplete_acquisition_cannot_store_supported_graph']),
 ('same-version-conflict-becomes-duplicate','source_lifecycle.py',"return Transition('conflict',True)","return Transition('duplicate',False)",['tests/test_t17_independent_lifecycle.py::test_same_version_changed_bytes_is_conflict_even_when_status_says_final']),
 ('drop-sticky-blocked-reference','source_lifecycle.py',"if ref in blocked or decision.state in", "if decision.state in", ['tests/test_t17_independent_lifecycle_review.py::test_quarantined_reference_does_not_resurrect_in_distinct_batch']),
 ('historical-clean-receipt-replay','source_lifecycle.py',"require(current is not None and _get(store,current[0])['batch']==batch)","pass  # mutation: accept stale historical batch",['tests/test_t17_independent_lifecycle_review.py::test_historical_replay_never_reports_prior_clean_authority']),
 ('drop-journal-sql-authority-binding','source_lifecycle.py',"require(type(state['invalidated']) is bool and state['invalidated'] is bool(invalidated))", "pass  # mutation: do not bind SQL authority flag", ['tests/test_t17_independent_lifecycle_review.py::test_hashed_journal_state_binds_sql_authority_flag']),
 ('forged-safe-text-attestation-accepted','safe_clinical_text.py',"if canonical(extraction) != canonical(expected):", "if False:", ['tests/test_t17_independent_document_safety.py::test_attestation_reparse_rejects_mutated_text_mapping_and_source']),
 ('drop-safe-original-attestation','long_document.py',"if m.get('format') in {'html','rtf'}:","if False:  # mutation: bypass exact rich-source attestation",['tests/test_t17_independent_safe_envelope_review.py']),
 ('script-is-clinical-text','safe_clinical_text.py',"_ALLOWED_TAGS = {'html',", "_ALLOWED_TAGS = {'script', 'html',", ['tests/test_t17_independent_document_safety.py::test_hidden_or_active_html_never_becomes_clinical_text']),
]
with tempfile.TemporaryDirectory(prefix='t17-independent-mutations-') as tmp:
 base=Path(tmp)
 shutil.copytree(root/'src',base/'src',ignore=shutil.ignore_patterns('__pycache__'))
 shutil.copytree(root/'tests',base/'tests',ignore=shutil.ignore_patterns('__pycache__'))
 results=[]
 for name,file,before,after,tests in mutations:
  target=base/'src/clinloop_engine'/file;original=target.read_text()
  if original.count(before)!=1:raise RuntimeError(f'Expected unique target: {name}')
  target.write_text(original.replace(before,after))
  command=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider',*tests]
  proc=subprocess.run(command,cwd=base,env={**os.environ,'PYTHONPATH':'.:src','PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,timeout=30)
  target.write_text(original)
  (out/f'independent-mutation-{name}.txt').write_text(proc.stdout+proc.stderr)
  results.append({'mutation':name,'source_file':file,'source_sha256':hashlib.sha256(original.encode()).hexdigest(),'exit_code':proc.returncode,'killed':proc.returncode==1,'selected_tests':tests})
 (out/'independent-mutations.json').write_text(json.dumps(results,indent=2)+'\n')
 print(json.dumps({'mutations':len(results),'killed':sum(r['killed'] for r in results),'all_killed':all(r['killed'] for r in results)}))
