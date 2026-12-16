"""Independent new adversarial development probes; source is never modified."""
import sys,json,hashlib,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from src.clinloop_engine.clinical_identity import *
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.target_intelligence import build_catalog,reconcile
texts={
 'ko-nfd-contralateral':unicodedata.normalize('NFD','좌측 유방 종괴 가 9 mm. 우측 종괴 가의 총생검 권고; Encounter/current.'),
 'ko-nfc-contralateral':'좌측 유방 종괴 가 9 mm. 우측 종괴 가의 총생검 권고; Encounter/current.',
 'en-fullwidth-contralateral':'Left breast mass A 9 mm. Ｒｉｇｈｔ ｃｏｒｅ ｂｉｏｐｓｙ of mass A recommended; Encounter/current.',
 'en-ascii-contralateral':'Left breast mass A 9 mm. Right core biopsy of mass A recommended; Encounter/current.',
 'ko-nfd-both-sides':unicodedata.normalize('NFD','좌측 유방 종괴 가 9 mm. 좌측 우측 종괴 가의 총생검 권고; Encounter/current.'),
 'raw-malformed-episode':'Left breast mass A 9 mm. Ｃｏｒｅ ｂｉｏｐｓｙ of mass A recommended; Encounter/ｃｕｒｒｅｎｔ.',
}
results=[]
for name,text in texts.items():
 p=PatientIdentity(SourceIdentity('independent-review','synthetic'),'p')
 rev=DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/review')),'v1',text)
 cat=build_catalog(rev,profile='s04');out=reconcile(rev,cat.id,profile='s04')
 results.append(dict(id=name,text=text,candidates=len(cat.candidates),coverage=[o.coverage.mode for o in out.obligations],actions=[[a.action,a.assertion] for a in out.actions],episode_refs=[[r.reference for r in o.episode.references] for o in out.obligations],finding_laterality=[f.mention.anatomy.laterality for f in out.findings],exact_evidence=all(text[e['start']:e['end']]==e['quote'] for e in cat.to_dict()['evidence'].values())))
D=Path(__file__).parent
report={'review_diff_sha256':hashlib.sha256((D/'review.diff').read_bytes()).hexdigest(),'source_sha256':{n:hashlib.sha256((ROOT/'src/clinloop_engine'/n).read_bytes()).hexdigest() for n in ('breast_semantics.py','target_intelligence.py')},'probes':results}
(D/'adversarial-review-cycle1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for x in results:print(x['id'],x['candidates'],x['coverage'],x['finding_laterality'])
