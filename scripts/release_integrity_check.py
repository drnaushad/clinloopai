"""Offline T20 manifest generator/verifier; clinical release always fails closed."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.clinloop_engine.release_integrity import build,digest,require_eligible,verify,ReleaseError

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--mode',choices=['synthetic-demo','clinical-release'])
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--output',type=Path);g.add_argument('--check',type=Path)
    p.add_argument('--trusted-sha256');p.add_argument('--require-eligible',action='store_true')
    a=p.parse_args()
    try:
        if a.output:
            manifest=build(a.root,a.mode)
            with a.output.open('x',encoding='utf8') as f:f.write(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
            print(json.dumps({'sha256':digest(manifest),'clinical_use_authorized':False}))
        else:
            manifest=json.loads(a.check.read_text())
            print(json.dumps((require_eligible if a.require_eligible else verify)(a.root,manifest,a.trusted_sha256)))
    except (ReleaseError,OSError,ValueError):
        print('Release integrity requires accountable review',file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
