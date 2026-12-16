"""Offline schema-v2 synthetic evaluator. No models, services or clinical writes."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.validation import instance_accuracy
from src.clinloop_engine.model_json import strict_object


def run(packet_path, output_path, *, reps=200, seed=42):
    raw=Path(packet_path).open('rb')
    with raw:
        data=raw.read(512001)
    if len(data)>512000:raise ValueError('Synthetic evaluation packet requires review')
    packet=strict_object(data.decode('utf8'))
    required={'schema_version','synthetic_only','reference_scope','eligible_case_ids','reference_cases','arms','mode'}
    if set(packet)!=required or type(packet['schema_version']) is not int or packet['schema_version']!=2 or packet['synthetic_only'] is not True:
        raise ValueError('Synthetic evaluation packet requires review')
    result=instance_accuracy.paired_compare(packet['reference_cases'],packet['arms'],
        eligible_case_ids=packet['eligible_case_ids'],reference_scope=packet['reference_scope'],mode=packet['mode'],reps=reps,seed=seed)
    result['provenance']={'evaluation_packet_sha256':hashlib.sha256(data).hexdigest(),
        'evaluator_sha256':hashlib.sha256(Path(instance_accuracy.__file__).read_bytes()).hexdigest(),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'synthetic_only':True,
        'reference_identity_authentication':'not established by packet declarations'}
    with Path(output_path).open('x',encoding='utf8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--reps',type=int,default=200);parser.add_argument('--seed',type=int,default=42)
    args=parser.parse_args()
    run(args.packet,args.output,reps=args.reps,seed=args.seed)
    print('Synthetic evaluation complete; no inference or clinical authorization')
