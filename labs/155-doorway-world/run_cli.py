import argparse,json
from pathlib import Path
from doorway_world.io import write_json,read_json

def main():
    p=argparse.ArgumentParser(description='Lab155 resumable selected-checkpoint evaluation')
    sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('plan');a.add_argument('--data',required=True);a.add_argument('--split',choices=['validation','test','OOD'],required=True);a.add_argument('--mode',choices=['single','dual'],required=True);a.add_argument('--out',required=True)
    a=sub.add_parser('evaluate');a.add_argument('--data',required=True);a.add_argument('--run',required=True);a.add_argument('--out',required=True)
    a.add_argument('--split',choices=['validation','test','OOD'],default='test');a.add_argument('--mode',choices=['single','dual'],default='dual');a.add_argument('--max-worlds',type=int)
    a.add_argument('--branch-mode',choices=['argmax','sample'],default='argmax');a.add_argument('--draw-index',type=int);a.add_argument('--chunk-size',type=int,default=1024)
    a=sub.add_parser('derive');a.add_argument('--prediction',required=True);a.add_argument('--out',required=True);a.add_argument('--branch-mode',choices=['argmax','sample'],required=True);a.add_argument('--draw-index',type=int)
    a=sub.add_parser('aggregate');a.add_argument('--summaries',nargs='+',required=True);a.add_argument('--out',required=True)
    args=vars(p.parse_args());command=args.pop('command')
    if command=='evaluate':
        from doorway_run.workflow import evaluate
        result=evaluate(**args)
    elif command=='derive':
        from doorway_run.workflow import derive
        result=derive(**args)
    elif command=='plan':
        from doorway_run.common import plan
        result,_=plan(args['data'],args['split'],args['mode'])
        if Path(args['out']).exists():raise FileExistsError(args['out'])
        write_json(args['out'],result)
    else:
        from doorway_run.report import aggregate
        result=aggregate([read_json(p) for p in args['summaries']])
        if Path(args['out']).exists():raise FileExistsError(args['out'])
        write_json(args['out'],result)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':main()
