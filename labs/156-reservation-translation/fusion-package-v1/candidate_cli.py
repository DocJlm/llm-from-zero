from pathlib import Path
import argparse,json
from reservation_candidates import prepare_neural,synthetic_edits,align_candidates,select_candidate,write_rows
from reservation_io import read_jsonl
if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    gen=sub.add_parser('generate');gen.add_argument('--inputs',required=True);gen.add_argument('--models',nargs=4,required=True);gen.add_argument('--out',required=True)
    gen.add_argument('--batch-size',type=int,default=8);gen.add_argument('--max-new-tokens',type=int,default=127);gen.add_argument('--threads',type=int,default=2)
    for name in ['perturb','select']:
        cmd=sub.add_parser(name);cmd.add_argument('--inputs',required=True);cmd.add_argument('--candidates',required=True);cmd.add_argument('--out',required=True)
    a=p.parse_args()
    if a.command=='generate':result=prepare_neural(a.inputs,a.models,a.out,a.batch_size,a.max_new_tokens,a.threads)
    else:
        inputs=read_jsonl(a.inputs);records=align_candidates(inputs,read_jsonl(a.candidates))
        rows=synthetic_edits(inputs,records) if a.command=='perturb' else [select_candidate(x,c) for x,c in zip(inputs,records)]
        write_rows(a.out,rows);result={'rows':len(rows),'origin':'synthetic_edits' if a.command=='perturb' else 'input_contract_selection','new_model_calls':0}
    print(json.dumps(result,ensure_ascii=False))
