import argparse,json,time
from pathlib import Path
from common import read_rows,write_rows,write_json,unique_rows,validate_policy

def make_policy(args):
    result={key:getattr(args,key)for key in ['strategy','thought_mode','query_budget','total_token_budget','thinking_token_budget']}
    validate_policy(result);return result
def policy_options(parser):
    parser.add_argument('--strategy',choices=['minimax','ordered','all','guess'],default='minimax')
    parser.add_argument('--thought-mode',choices=['none','bounds'],default='none')
    parser.add_argument('--query-budget',type=int,default=6)
    parser.add_argument('--total-token-budget',type=int,default=256)
    parser.add_argument('--thinking-token-budget',type=int,default=0)
def main():
    parser=argparse.ArgumentParser(description='Original finite-query reference; no model weights required')
    subs=parser.add_subparsers(dest='command',required=True)
    for name in ['reference','score']:
        p=subs.add_parser(name);p.add_argument('--inputs',required=True);p.add_argument('--worlds',required=True);p.add_argument('--out',required=True);policy_options(p)
        if name=='score':p.add_argument('--responses',required=True)
    args=parser.parse_args();policy=make_policy(args);inputs=read_rows(args.inputs);worlds=read_rows(args.worlds)
    if args.command=='reference':
        from environment import run_reference
        from independent_score import evaluate
        started=time.perf_counter();out=Path(args.out);out.mkdir(exist_ok=False,parents=True)
        im=unique_rows(inputs);wm=unique_rows(worlds)
        if set(im)!=set(wm):raise ValueError('world ids mismatch')
        responses=[run_reference(row,wm[row['id']],policy)for row in inputs]
        write_rows(out/'responses.jsonl.gz',responses)
        report=evaluate(inputs,worlds,responses,policy);write_json(out/'score.json',report)
        write_json(out/'policy.json',policy)
        write_json(out/'runtime.json',{'reference_and_score_seconds':time.perf_counter()-started,'neural_calls':0,'backward_calls':0,'optimizer_updates':0})
    else:
        from independent_score import evaluate
        report=evaluate(inputs,worlds,read_rows(args.responses),policy);write_json(args.out,report)
    print(json.dumps({k:v for k,v in report.items()if k!='rows'},ensure_ascii=False))
if __name__=='__main__':main()
