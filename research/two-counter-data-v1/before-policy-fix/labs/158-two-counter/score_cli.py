"""Portable standard-library scorer: only public inputs and actual submitted events."""
import argparse
from counter_io import read_jsonl,write_json
from independent_score import score

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--responses',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();result=score(read_jsonl(a.inputs),read_jsonl(a.responses));write_json(a.out,result)
    print({k:v for k,v in result.items() if k!='details'})
