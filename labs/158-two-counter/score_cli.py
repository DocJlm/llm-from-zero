"""Portable standard-library scorer: only public inputs and actual submitted events."""
import argparse
from counter_io import read_jsonl,write_json,policy
from independent_score import score

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--responses',required=True);p.add_argument('--out',required=True)
    p.add_argument('--mode',choices=['U','S','F','H'],default='U');p.add_argument('--thinking-budget',type=int);p.add_argument('--max-new-tokens',type=int,default=128)
    a=p.parse_args();requested=policy(a.mode,a.thinking_budget,a.max_new_tokens)
    result=score(read_jsonl(a.inputs),read_jsonl(a.responses),requested);write_json(a.out,result)
    print({k:v for k,v in result.items() if k!='details'})
