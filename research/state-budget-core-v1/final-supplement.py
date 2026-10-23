from pathlib import Path
import sys,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget';sys.path.insert(0,str(L))
import torch
from model import Model
torch.set_num_threads(1);torch.manual_seed(147);m=Model().eval();x=torch.tensor([[1,3,32,33,4,5]])
with torch.no_grad():
 a=m(x)['logits'];b=m(torch.cat([x,torch.zeros(1,3,dtype=torch.long)],1))['logits'];torch.testing.assert_close(a,b[:,:6],atol=5e-5,rtol=5e-5);assert b[:,6:].eq(0).all()
same=[]
for p in sorted((L/'data-v1').glob('*.jsonl')):
 assert p.read_bytes()==(L/'data-v2'/p.name).read_bytes();same.append(p.name)
assert len(same)==5
report={'passed':True,'right_padding_output_error':float((a-b[:,:6]).abs().max()),'right_padding_logits_zero':True,'model_forward_attempts':2,'model_forward_completed':2,'optimizer_updates':0,'data_v1_v2_same_jsonl_files':same,'change':'Only data manifest schema/codec identity changed; sample bytes retained','current_data':'data-v2','current_protocol':'bytes147-v2'}
with (D/'final-supplement.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(report)
