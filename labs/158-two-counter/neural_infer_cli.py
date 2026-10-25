import argparse,json
from pathlib import Path
import torch
from counter_io import read_jsonl,write_json,write_jsonl,policy
from neural_infer import load_export,infer

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--inputs',required=True);p.add_argument('--out',required=True)
    p.add_argument('--mode',choices=['U','S','F','H'],default='U');p.add_argument('--thinking-budget',type=int);p.add_argument('--max-new-tokens',type=int,default=128);p.add_argument('--no-cache',action='store_true')
    a=p.parse_args();torch.set_num_threads(1);torch.use_deterministic_algorithms(True);requested=policy(a.mode,a.thinking_budget,a.max_new_tokens)
    out=Path(a.out);out.mkdir(exist_ok=False);model,metadata=load_export(a.model);responses,ledger=infer(model,read_jsonl(a.inputs),requested,not a.no_cache)
    write_jsonl(out/'responses.jsonl',responses);write_json(out/'work.json',{'policy':requested,'trained_step':metadata['trained_step'],'weights_hash':metadata['weights_hash'],'use_cache':not a.no_cache,'rows':ledger,
      'forward_calls':sum(r['forward_calls'] for r in ledger),'input_token_positions':sum(r['input_token_positions'] for r in ledger),'generated_tokens':sum(r['generated_tokens'] for r in ledger),'backwards':0,'optimizer_updates':0})
    print({'responses':len(responses),'work':model.work})
