from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'labs/148-rule-drafts'))
import torch,model
torch.set_num_threads(2);torch.manual_seed(150);m=model.RuleDraftModel(model.Config(hidden=8,q_heads=2,kv_heads=1,head_dim=6,dense=12,experts=4,expert_width=6,context=64)).double().eval()
ids=torch.tensor([[257,0,259,50,262]]);valid=ids!=0;docs=torch.where(valid,torch.zeros_like(ids),torch.full_like(ids,-1));error=None
with torch.no_grad():
 try:m(ids,valid,docs)
 except ValueError as e:error=str(e)
assert error=='Position identity',error
result={'observed_failure':True,'error':error,'input_ids':ids.tolist(),'reason':'Removing invalid MTP adjacent pairs creates gaps in consumed-token positions; strict count-from-one validation rejects valid position2','model_counters':model.COUNTERS,'optimizer_updates':0,'autograd_calls':0}
with (Path(__file__).parent/'padding-probe-v2.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print(result)
