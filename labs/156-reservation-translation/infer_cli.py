from pathlib import Path
import argparse,hashlib,json,time
import torch
from reservation_io import read_jsonl
from reservation_infer import load_bundle,translate

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--inputs',required=True);p.add_argument('--out',required=True)
    p.add_argument('--max-new-tokens',type=int,default=127);p.add_argument('--batch-size',type=int,default=8);p.add_argument('--threads',type=int,default=2);a=p.parse_args()
    if a.batch_size<1 or a.threads<1:raise ValueError('positive batch and threads required')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(a.threads);torch.use_deterministic_algorithms(True)
    started=time.perf_counter();model,vocab,bundle=load_bundle(a.model);rows=read_jsonl(a.inputs)
    if len({(r['id'],r['instruction_lang']) for r in rows})!=len(rows) or not rows:raise ValueError('empty or duplicate inputs')
    responses=[]
    for i in range(0,len(rows),a.batch_size):responses.extend(translate(model,vocab,rows[i:i+a.batch_size],a.max_new_tokens))
    with (out/'responses.jsonl').open('x',encoding='utf8',newline='\n') as f:
        for row in responses:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
    report={'rows':len(rows),'calls':dict(model.calls),'seconds':time.perf_counter()-started,'model_state':bundle['state_digest'],
            'input_sha256':hashlib.sha256(Path(a.inputs).read_bytes()).hexdigest(),'max_new_tokens':a.max_new_tokens,'batch_size':a.batch_size,
            'eos':sum(r['generation_status']=='eos' for r in responses),'budget_exhausted':sum(r['generation_status']=='budget_exhausted' for r in responses)}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(report))
