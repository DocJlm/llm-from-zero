from pathlib import Path
import json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json,encode_input,prefill_ids,TOKENS
from neural_infer import load_export

torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
root=L/'neural-outputs/core-v1';tasks={t['id']:t for t in read_jsonl(root/'inputs.jsonl')};model,_=load_export(L/'neural-runs/core-v1/continuous/inference.pt')
max_error=0.;replayed=0;rows=[];snippets=[]
with torch.no_grad():
    for file in sorted(root.glob('*.responses.jsonl')):
        label=file.name.removesuffix('.responses.jsonl')
        for index,response in enumerate(read_jsonl(file)):
            task=tasks[response['id']];p=response['policy'];events=response['events'];base=encode_input(task,p);prefill=prefill_ids(p)
            if prefill:base=base[:-len(prefill)]
            generated=[(i,e) for i,e in enumerate(events) if e['kind']=='generated']
            if not generated:
                rows.append({'condition':label,'id':task['id'],'replayed_tokens':0,'max_abs_error':None});continue
            full=base+[e['token_id'] for e in events];logits,_=model(torch.tensor([full[:-1]],dtype=torch.long));lp=logits[0].log_softmax(dim=-1)
            errors=[abs(float(lp[len(base)+i-1,e['token_id']])-e['logprob']) for i,e in generated]
            error=max(errors);assert error<3e-6,(label,task['id'],error)
            max_error=max(max_error,error);replayed+=len(generated);rows.append({'condition':label,'id':task['id'],'replayed_tokens':len(generated),'max_abs_error':error})
            if index==0 and label in ['U','S-0','F-0','F-16']:
                snippets.append({'condition':label,'id':task['id'],'first_32_events':[{'kind':e['kind'],'token':TOKENS[e['token_id']]} for e in events[:32]],'stop_reason':response['stop_reason']})
assert replayed==19559
record={'passed':True,'responses':len(rows),'replayed_generated_token_logprobs':replayed,'max_abs_error':max_error,'model_work':model.work,
        'new_generated_tokens':0,'backwards':0,'optimizer_updates':0,'method':'one full causal teacher-forced pass per nonempty response; prefill/forced tokens included in context but have no claimed logprob','rows':rows,'observed_snippets':snippets}
write_json(D/'probability-replay.json',record);print(json.dumps({k:v for k,v in record.items() if k not in ['rows','observed_snippets']},ensure_ascii=False))
