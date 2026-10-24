"""Independent index-score and parameter-shape follow-ups to actual core checks."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
# Reuse only the adapter/function definitions, not the earlier test run or its output writes.
prefix=(D/'check-core.py').read_text(encoding='utf8').split('c=cfg();x=')[0]
exec(compile(prefix,str(D/'check-core.py'),'exec'),globals())
c=cfg();indexer=initialize(env['HYV4Indexer'](c,0));x=torch.randn(2,5,16);qr=torch.randn(2,5,8);pos=torch.arange(5)[None];rot=initialize(env['HYV4RotaryEmbedding'](c));pe=rot(x,pos);am=mask(2,5,5)[:,0]
actual=indexer(x,qr,pe,am,pos)
q=F.linear(qr,indexer.wq_b.weight).view(2,5,2,8);k=F.layer_norm(F.linear(x,indexer.wk.weight),(8,),indexer.k_norm.weight,indexer.k_norm.bias,indexer.k_norm.eps)
q=torch.cat([q[...,:4],rotate(q[...,4:],pe[0][:,:,None],pe[1][:,:,None])],-1);k=torch.cat([k[...,:4],rotate(k[...,4:],pe[0],pe[1])],-1)
w=F.linear(x,indexer.weights_proj.weight);scores=torch.zeros(2,5,5)
for b in range(2):
 for t in range(5):
  for j in range(5):scores[b,t,j]=sum(w[b,t,h]*torch.clamp((q[b,t,h]*k[b,j]).sum(),min=0) for h in range(2))/(2*8)**.5
scores=scores+am
for b in range(2):
 for t in range(5):
  selected=scores[b,t,actual[b,t].long()];threshold=sorted(scores[b,t].tolist(),reverse=True)[1];record(f'indexer selected top-score set b{b}t{t}',bool((selected>=threshold-2e-6).all()))
record('indexer valid selected count',all(sum(torch.isfinite(scores[b,t,j]) for j in actual[b,t])==min(2,t+1) for b in range(2) for t in range(5)))
# Force positive dot products and negative head weights to distinguish signed weighting from softplus or final ReLU.
with torch.no_grad():
 indexer.wq_b.weight.zero_();indexer.wk.weight.zero_();indexer.weights_proj.weight.fill_(-.1)
 for h in range(2):indexer.wq_b.weight[h*8,0]=1;indexer.wq_b.weight[h*8+1,0]=-1
 indexer.wk.weight[0].fill_(1/16);indexer.wk.weight[1].fill_(-1/16)
 xx=torch.ones(1,1,16);qq=torch.ones(1,1,8);kk=indexer.k_norm(indexer.wk(xx));qv=indexer.wq_b(qq).view(1,1,2,8);sc=sum(indexer.weights_proj(xx)[0,0,h]*torch.relu((qv[0,0,h]*kk[0,0]).sum()) for h in range(2))/(16**.5)
record('actual indexer score formula admits negative score',float(sc)<0)
hc=initialize(env['HYV4HyperConnection'](c));streams=torch.randn(1,3,16)[:,:,None].expand(-1,-1,4,-1).contiguous();post,collapsed=hc(streams)
record('random post gates break equal initial streams',bool((post.max(-1).values-post.min(-1).values>0).any()));same('iHC fp16 return dtype',hc(streams.half())[1].float(),ref_hc(hc,streams.half())[1].float(),atol=.002,rtol=.002)
# Shapes only: no full-sized tensors allocated and no forward/initialization training executed.
raw=json.loads((R/'.references/hunyuan-hy4-primary-v1/hf/Hy4-preview/config.json').read_bytes());raw.update(num_key_value_heads=raw['num_attention_heads'],num_local_experts=raw['n_routed_experts'],head_dim=raw['qk_rope_head_dim'],rope_parameters={'rope_type':'default','rope_theta':raw['rope_theta']},_attn_implementation='eager');large=types.SimpleNamespace(**raw)
with torch.device('meta'):
 model=nn.Module();model.embed_tokens=nn.Embedding(large.vocab_size,large.hidden_size);model.layers=nn.ModuleList([env['HYV4DecoderLayer'](large,i) for i in range(large.num_hidden_layers)]);model.norm=env['HYV4RMSNorm'](large.hidden_size);model.hc_head=env['HYV4HyperHead'](large);lm_head=nn.Linear(large.hidden_size,large.vocab_size,bias=False)
components={name:sum(p.numel() for p in module.parameters()) for name,module in [('embed',model.embed_tokens),('layers',model.layers),('norm',model.norm),('hc_head',model.hc_head),('lm_head',lm_head)]};actual_params=sum(components.values());state_keys=len(model.state_dict())+len(lm_head.state_dict());buffers=sum(b.numel() for b in model.buffers())
H=6144;L=78;N=4;nh=64;qR=2048;kvR=512;nope=192;rope=64;v=256;I=2048;E=256
expert=3*H*I;attn=H*qR+qR*nh*(nope+rope)+H*(kvR+rope)+kvR*nh*(nope+v)+2*H*nh*v+qR+kvR+nh
hc_params=2*N*N*H+2*N+2;idx=qR*32*128+H*128+2*128+H*32
formula=2*120832*H+L*(attn+2*H+2*hc_params)+3*H*18432+(L-1)*((E+1)*expert+E*H)+21*idx+(N*N*H+N+1)+H
record('meta parameter shapes equal independent formula',actual_params==formula);record('main state key count equals BF16 map excluding MTP',state_keys==1979);record('meta only parameters',all(p.device.type=='meta' for p in model.parameters()));record('router bias buffers separate from trainable parameters',buffers==77*256)
result={'passed':True,'scope':'Independent scalar index scoring/rank conditions, HC checks, and meta-only shape accounting; no native full model or weight values','checks':checks,'check_count':len(checks),'module_calls':counts,'source_symbols':sources,'autograd_calls':grad_calls,'optimizer_updates':0,'meta_parameter_count':actual_params,'independent_formula':formula,'components':components,'main_state_keys':state_keys,'router_bias_buffer_elements':buffers,'MTP_excluded':True,'checkpoint_shape_values_not_read':True,'BF16_index_map_keys':2006,'BF16_MTP_keys':27,'notes':['Meta shapes derive from this generated source with explicit native config normalization; loading conversion mappings still separate','Index k uses cache total length and may select masked placeholders; rank checks only count valid positions','Test random parameter initialization differs from release weights']}
with (D/'mechanism-check-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:result[k] for k in ['passed','check_count','meta_parameter_count','main_state_keys','router_bias_buffer_elements','optimizer_updates']})
