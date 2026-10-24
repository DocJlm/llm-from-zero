from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'labs/149-index-reuse'))
import torch,model
torch.set_num_threads(2);torch.manual_seed(149)
c=model.Config(hidden=24,layers=3,heads=2,q_rank=12,kv_rank=8,nope_dim=8,rope_dim=4,value_dim=8,index_heads=2,index_dim=8,top_k=8,ffn=32,streams=4,indexer_types=('F','S','F'),context=48);m=model.IndexReuseModel(c).double();r=m(torch.tensor([[7,8,9,10]]),collect_kl=True);names=['indexer','last_ffn','lm_head'];params=[m.blocks[0].attn.indexer.key.weight,m.blocks[-1].ff.down.weight,m.head.weight];grads=torch.autograd.grad(r['index_loss'],params,allow_unused=True)
rows={n:{'is_none':g is None,'abs_sum':None if g is None else float(g.abs().sum())} for n,g in zip(names,grads)};assert rows['indexer']['abs_sum']>0 and rows['last_ffn']['abs_sum']==rows['lm_head']['abs_sum']==0
result={'observed':rows,'cause':'loss initialized as logits.sum()*0 creates an unnecessary zero-gradient connection to final layers/head; actual teacher tensors are detached','repair':'Initialize scalar index loss with logits.new_zeros(()) instead; no eligible index queries produce a constant zero loss','model_counters':dict(model.COUNTERS),'autograd_calls':1,'optimizer_updates':0}
with (D/'kl-diagnosis-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')
print(result)
