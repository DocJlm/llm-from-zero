import argparse,json
from pathlib import Path
from counter_io import read_jsonl,write_json
from run_layer import prepare,summaries,make_plan,aggregate_seeds,full_run_proof

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('prepare');a.add_argument('--data',required=True);a.add_argument('--profile',choices=['diagnostic','full'],required=True);a.add_argument('--out',required=True)
    a=sub.add_parser('plan');a.add_argument('--lab',required=True);a.add_argument('--out',required=True)
    a=sub.add_parser('report')
    for name in ['requests','responses','registry','pairs','out']:a.add_argument('--'+name,required=True)
    for name in ['training-run','queue-state','plan']:a.add_argument('--'+name)
    a.add_argument('--seed',type=int)
    a=sub.add_parser('aggregate');a.add_argument('--plan',required=True);a.add_argument('--reports',required=True);a.add_argument('--out',required=True)
    args=p.parse_args()
    if args.command=='prepare':result={'prepared_requests':len(prepare(args.data,args.profile,args.out))}
    elif args.command=='plan':result=make_plan(args.lab,args.out)
    elif args.command=='report':
        records=read_jsonl(args.responses);result=summaries(read_jsonl(args.requests),records,read_jsonl(args.registry),json.loads(Path(args.pairs).read_text(encoding='utf8')))
        extra=[args.training_run,args.queue_state,args.plan,args.seed]
        if any(v is not None for v in extra):
            if any(v is None for v in extra):p.error('full report needs training-run, queue-state, plan and seed together')
            result=full_run_proof(result,args.plan,args.training_run,args.queue_state,args.requests,records,args.seed)
        write_json(args.out,result)
    else:
        plan=json.loads(Path(args.plan).read_text(encoding='utf8'));reports=[json.loads(p.read_text(encoding='utf8')) for p in sorted(Path(args.reports).glob('*.json'))]
        result=aggregate_seeds(plan['seeds'],reports,plan['plan_signature']);write_json(args.out,result)
    print({k:v for k,v in result.items() if k not in ['details','groups','pairs','commands','locks']})
