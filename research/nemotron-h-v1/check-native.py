"""Exercise selected unmodified definitions from the pinned 8B file using small CPU tensors."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import torch
from torch import nn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/nemotron-h-20261114.json').read_bytes())
model = next(r for r in manifest['models'] if '/Nemotron-H-8B-' in r['repository'])
entry = next(e for e in model['files'] if e['file'].endswith('modeling_nemotron_h.py'))
source = ROOT/manifest['snapshot']/entry['file']
assert sha256(source.read_bytes()).hexdigest()==entry['sha256']
names = {'pad_tensor_by_size','reshape_into_chunks','segment_sum','repeat_kv','NemotronHAttention'}
body = [n for n in ast.parse(source.read_text('utf8')).body if getattr(n,'name',None) in names]
assert {n.name for n in body} == names
import __future__
ns = dict(torch=torch, nn=nn)
exec(compile(ast.Module(body=body,type_ignores=[]),str(source),'exec',
             flags=__future__.annotations.compiler_flag,dont_inherit=True),ns)
torch.set_num_threads(1)
torch.manual_seed(179)
dtype = torch.float64
cfg = SimpleNamespace(hidden_size=12, num_attention_heads=4, attention_head_dim=4, num_key_value_heads=2,
                      attention_bias=False, attention_dropout=0., max_position_embeddings=64)
attention = ns['NemotronHAttention'](cfg,layer_idx=0).to(dtype).eval()
rows = []
with torch.no_grad():
    for length in (1,3,4,5,8,9):
        x = torch.randn(2,length,12,dtype=dtype)
        y = attention(x)[0]
        query = attention.q_proj(x).reshape(2,length,4,4)
        key = attention.k_proj(x).reshape(2,length,2,4)
        value = attention.v_proj(x).reshape(2,length,2,4)
        manual = torch.empty_like(query)
        for t in range(length):
            for head in range(4):
                logits = (query[:,t:t+1,head] * key[:,:t+1,head//2]).sum(-1)/2
                manual[:,t,head] = (logits.softmax(-1)[:,:,None]*value[:,:t+1,head//2]).sum(1)
        diff = (y-attention.o_proj(manual.flatten(2))).abs().max().item()
        assert diff<1e-12,diff
        for rank in (3,4):
            t = x if rank==3 else query
            chunks = ns['reshape_into_chunks'](t,(-length)%4,4)
            flat = chunks.flatten(1,2)
            assert torch.equal(t,flat[:,:length]) and torch.count_nonzero(flat[:,length:])==0
        # Exponentiating the causal segment sums yields the product of decays on (j, i].
        log_decay = -torch.rand(2,length,dtype=dtype)
        observed = ns['segment_sum'](log_decay).exp()
        target = torch.zeros_like(observed)
        for i in range(length):
            for j in range(i+1):
                target[:,i,j] = log_decay[:,j+1:i+1].exp().prod(-1)
        delta = (observed-target).abs().max().item()
        assert delta<1e-12,delta
        rows.append(dict(length=length,gqa_max_error=diff,segment_product_max_error=delta,
                         pad=(-length)%4,chunk_size=4,input_ranks=[3,4]))
result=dict(revision=model['revision'],source_sha256=entry['sha256'],source_lines={n.name:[n.lineno,n.end_lineno] for n in body},
            torch_version=torch.__version__,device='cpu',dtype='float64',seed=179,random_weights=True,rows=rows)
(HERE/'native-operators.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(rows)
