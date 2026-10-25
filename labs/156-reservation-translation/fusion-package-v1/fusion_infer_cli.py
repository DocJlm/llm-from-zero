from pathlib import Path
import argparse,hashlib,json,time
import torch
from reservation_io import read_jsonl
from reservation_candidates import align_candidates,write_rows
from reservation_fusion import load_fusion,fusion_translate
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['model','inputs','candidates','out']:p.add_argument('--'+name,required=True)
    p.add_argument('--batch-size',type=int,default=4);p.add_argument('--threads',type=int,default=2);p.add_argument('--max-new-tokens',type=int,default=127)
    a=p.parse_args()
    if a.batch_size<1 or a.threads<1:raise ValueError('positive batch/threads required')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(a.threads);torch.use_deterministic_algorithms(True);started=time.perf_counter()
    model,vocab,bundle=load_fusion(a.model);inputs=read_jsonl(a.inputs);candidates=align_candidates(inputs,read_jsonl(a.candidates));responses=[]
    for start in range(0,len(inputs),a.batch_size):responses+=fusion_translate(model,vocab,inputs[start:start+a.batch_size],candidates[start:start+a.batch_size],a.max_new_tokens)
    write_rows(out/'responses.jsonl',responses)
    report={'rows':len(inputs),'calls':dict(model.calls),'seconds':time.perf_counter()-started,'state_digest':bundle['state_digest'],
            'inputs_sha256':hashlib.sha256(Path(a.inputs).read_bytes()).hexdigest(),'candidates_sha256':hashlib.sha256(Path(a.candidates).read_bytes()).hexdigest(),
            'origin_counts':{key:sum(c['origin']==key for c in candidates) for key in sorted({c['origin'] for c in candidates})},
            'budget_exhausted':sum(r['generation_status']=='budget_exhausted' for r in responses),'provider_generation_cost_included':False,
            'cost_note':'add the matching candidates-manifest provider costs; this report measures fusion only'}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(report))
