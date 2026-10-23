from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget';sys.path.insert(0,str(L))
import torch
import codec
from common import load_file
from model import Model,collate,loss_parts
torch.set_num_threads(1);torch.manual_seed(147);rows,_=load_file(L/'data-v2','train.jsonl')
def size(row):return len(codec.supervised(row['prompt'],row['mode'],row['answer'],row['certificate'],row['teacher_mode'])['x'])
chosen=[max((r for r in rows if r['mode']==mode and r['teacher_mode']=='trace'),key=size) for mode in ['trace','auto']]
m=Model().train();x,y,mask,answer_mask=collate(chosen);value=m(x,mask);loss,ce,ace,counts=loss_parts(value,y,answer_mask);loss.backward()
assert x.shape[1]>256 and all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in m.parameters())
result={'passed':True,'training_sample_ids':[r['sample_id'] for r in chosen],'input_shape':list(x.shape),'supervised_counts':counts,'loss':float(loss.detach()),'target_ce':float(ce.detach()),'answer_ce':float(ace.detach()),'model_forward_attempts':1,'model_forward_completed':1,'backward_calls':1,'optimizer_updates':0,'all_gradients_finite':True,'data_scope':'train.jsonl only; no held-out labels read'}
with (D/'long-target-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(result)
