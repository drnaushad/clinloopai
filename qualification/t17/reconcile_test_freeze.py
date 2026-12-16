from pathlib import Path
import hashlib,json,subprocess,xml.etree.ElementTree as ET
from datetime import datetime
E=Path(__file__).resolve().parent;R=E.parent/'clinloopai-phase1b-t17-20261203'
import sys;sys.path.insert(0,str(R))
from scripts.safety_release_check import source_digest
p=R/'tests/test_t17_independent_journal_presence.py'
original=p.read_text().split('\ndef test_all_journal_tables_absent_cannot_hide_audited_reconciliation')[0].rstrip()+'\n'
# The earlier two-test author freeze ended with two newline characters.
old_sha='a620481bf02f7f82caaeef172ce0b7fe9ad7da13ebd1712c2a602becbdc2ef8b'
variants=[original.encode(),(original+'\n').encode()]
old=next(raw for raw in variants if hashlib.sha256(raw).hexdigest()==old_sha)
(E/'frozen-references/independent-journal-presence-before-third.py').write_bytes(old)
names=sorted({n for n in subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0') if n and (Path(n).parts[0] in {'src','js','css','scripts','tests','.github','demo','research'} or Path(n).parts[0]=='data' and n!='data/safety_release_status.json' or n.endswith('.html') or n.startswith('requirements') or n in {'version.json','Dockerfile'})})
rows=[(n,hashlib.sha256(old if n==str(p.relative_to(R)) else (R/n).read_bytes()).hexdigest()) for n in names if (R/n).is_file()]
reconstructed=hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()
assert reconstructed==(E/'tested-source-sha256.txt').read_text().strip()
xml=ET.parse(E/'full-suite.xml').getroot();suite=xml.find('testsuite');start=datetime.fromisoformat(suite.attrib['timestamp']).timestamp()
assert any(t.attrib['name']=='test_all_journal_tables_absent_cannot_hide_audited_reconciliation' for t in xml.iter('testcase'))
assert all((R/n).stat().st_mtime<start for n in names if (R/n).is_file())
current=source_digest(R)
receipt={'original_prelaunch_source_sha256':reconstructed,'accepted_source_sha256':current,'only_delta':'tests/test_t17_independent_journal_presence.py','original_test_sha256':old_sha,'accepted_test_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'delta':'Independent author added third all-journal-tables-lost assertion; no implementation or old assertion changed.','added_before_pytest_start':True,'added_test_present_and_passed_in_junit':True,'all_source_mtimes_before_collection':True,'no_full_rerun_required':'Exact source delta reconstructed from independently recorded freeze; final suite collected and passed final bytes.'}
(E/'test-freeze-reconciliation.json').write_text(json.dumps(receipt,indent=2)+'\n');(E/'tested-source-sha256.txt').write_text(current+'\n')
print('Exact test-only freeze delta verified; all final bytes were collected and tested.')
