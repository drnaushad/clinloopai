"""T21 exclusive private synthetic preparation/scoring; never study activation."""
from pathlib import Path
import argparse
import os
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts.reference_study import read,encoded
from src.validation.clinical_study import validate_design,blinded_packet,study_gate,dry_run,keys,require
from src.validation.reference_integrity import digest


def write_private(path,value):
    raw=encoded(value)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def prepare(request,output):
    value=read(request);keys(value,{'packet','manifest','design','release_pin'})
    validation=validate_design(value['packet'],value['manifest'],value['design'])
    gate=study_gate(value['release_pin'],{})
    reviews=[blinded_packet(value['packet'],c['id'],r['reviewer_id']) for c in value['packet']['cases'] for r in c['annotations']]
    # This coordinator bundle contains gold separately. Only each review_packets
    # element may be delivered to its assigned reviewer through approved custody.
    result={'schema':'clinloop.t21.prepared.v1',**value,'design_validation':validation,'gate':gate,
        'review_packets':reviews,'coordinator_only':True,'clinical_use_authorized':False}
    result['sha256']=digest(result);write_private(output,result);return result


def score(study,predictions,output,*,reps=100,seed=42):
    prepared=read(study)
    expected={'schema','packet','manifest','design','release_pin','design_validation','gate','review_packets','coordinator_only','clinical_use_authorized','sha256'}
    keys(prepared,expected);require(prepared['schema']=='clinloop.t21.prepared.v1')
    require(prepared['coordinator_only'] is True and prepared['clinical_use_authorized'] is False)
    require(digest({k:v for k,v in prepared.items() if k!='sha256'})==prepared['sha256'])
    validation=validate_design(prepared['packet'],prepared['manifest'],prepared['design'])
    require(validation==prepared['design_validation'] and prepared['gate']==study_gate(prepared['release_pin'],{}))
    expected_reviews=[blinded_packet(prepared['packet'],c['id'],r['reviewer_id']) for c in prepared['packet']['cases'] for r in c['annotations']]
    require(digest(expected_reviews)==digest(prepared['review_packets']))
    run=read(predictions);keys(run,{'arms','commitment'})
    result=dry_run(prepared['packet'],prepared['manifest'],run['arms'],run['commitment'],prepared['design'],reps=reps,seed=seed)
    result['prepared_study_sha256']=prepared['sha256'];result['release_pin']=prepared['release_pin']
    write_private(output,result);return result


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='operation',required=True)
    a=sub.add_parser('prepare');a.add_argument('--request',type=Path,required=True);a.add_argument('--output',type=Path,required=True)
    a=sub.add_parser('score');a.add_argument('--study',type=Path,required=True);a.add_argument('--predictions',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--reps',type=int,default=100);a.add_argument('--seed',type=int,default=42)
    args=p.parse_args()
    try:
        if args.operation=='prepare':prepare(args.request,args.output)
        else:score(args.study,args.predictions,args.output,reps=args.reps,seed=args.seed)
    except (ValueError,OSError,TypeError,KeyError):
        print('Synthetic study preparation requires independent review',file=sys.stderr);return 1
    print('Synthetic study artifact saved; clinical enrollment and metrics remain unauthorized');return 0
if __name__=='__main__':raise SystemExit(main())
