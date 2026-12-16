"""Staged, offline synthetic reference commitments. Never inference or approval."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.clinloop_engine.model_json import strict_object
from src.validation.reference_integrity import freeze_reference,freeze_predictions,evaluate_reference,digest


def read(path):
    with Path(path).open('rb') as f:data=f.read(512001)
    try:return strict_object(data.decode('utf8'))
    except (ValueError,UnicodeError):raise ValueError('Synthetic study input requires review') from None


def encoded(value):
    data=json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
    if len(data)>512000:raise ValueError('Synthetic study input requires review')
    return data


def write(path,value):
    data=encoded(value)
    with Path(path).open('xb') as stream:stream.write(data)


def prepare(packet_path,output):
    packet=read(packet_path);manifest=freeze_reference(packet)
    encoded(packet);encoded(manifest)
    directory=Path(output);directory.mkdir(mode=0o700)
    write(directory/'packet.json',packet);write(directory/'manifest.json',manifest)
    return manifest


def _study(directory):
    directory=Path(directory);packet=read(directory/'packet.json');manifest=read(directory/'manifest.json')
    if digest(freeze_reference(packet))!=digest(manifest):raise ValueError('Synthetic study input requires review')
    return packet,manifest


def commit(directory,arms_path,output):
    _,manifest=_study(directory);arms=read(arms_path)
    result={'arms':arms,'commitment':freeze_predictions(arms,manifest)}
    write(output,result);return result


def score(directory,predictions,output,*,partition='development',reps=100,seed=42):
    packet,manifest=_study(directory);run=read(predictions)
    if set(run)!={'arms','commitment'}:raise ValueError('Synthetic study input requires review')
    result=evaluate_reference(packet,manifest,run['arms'],run['commitment'],partition=partition,reps=reps,seed=seed)
    write(output,result);return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare');p.add_argument('--packet',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('commit');p.add_argument('--study',type=Path,required=True);p.add_argument('--arms',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('score');p.add_argument('--study',type=Path,required=True);p.add_argument('--predictions',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--partition',choices=['development','evaluation'],default='development');p.add_argument('--reps',type=int,default=100);p.add_argument('--seed',type=int,default=42)
    a=parser.parse_args()
    if a.command=='prepare':prepare(a.packet,a.output)
    elif a.command=='commit':commit(a.study,a.arms,a.output)
    else:score(a.study,a.predictions,a.output,partition=a.partition,reps=a.reps,seed=a.seed)
    print('Synthetic reference operation complete; human qualification and clinical authorization remain pending')
if __name__=='__main__':main()
