"""CPU checks of reviewed upstream masks and two tiny random VAE configurations.

No pretrained weights, no training, no DiT neural forward. The package root is
not imported, avoiding the unrelated missing rotary-embedding-torch dependency.
"""
from pathlib import Path
import hashlib
import importlib
import json
import os
import sys
import types

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
OUT=D/'attention-vae-v2.json';assert not OUT.exists()
os.environ['HF_HUB_OFFLINE']='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
sys.path.insert(0,str(R/'.venv-dense/Lib/site-packages'))
sys.path.insert(0,str(R/'.references/cola-code-v1/einops/unpacked'))
import torch
import transformers
import einops
torch.set_num_threads(1)
P=R/'.references/cola-code-v1/repo/cola_dlm'
pkg=types.ModuleType('cola_review');pkg.__path__=[str(P)]
sys.modules[pkg.__name__]=pkg
attention=importlib.import_module('cola_review.attention_utils')
vae_mod=importlib.import_module('cola_review.modeling_cola_vae')
cfg_mod=importlib.import_module('cola_review.configuration_cola_vae')
device=torch.device('cpu')

def shape(lens): return torch.tensor(lens,dtype=torch.long).reshape(-1,1)
def coords(lens, qlens=None):
    return [(b,i) for b,L in enumerate(lens)
            for i in range(0 if qlens is None else L-qlens[b],L)]

mask_rows=[];mask_cells=0
for bs in [1,2,4]:
    for lens in [[bs],[2*bs],[bs,3*bs],[0,2*bs]]:
        for mode in ['full','suffix']:
            qlens=lens if mode=='full' else [min(L,bs) for L in lens]
            oracle=torch.tensor([[qb==kb and (qi//bs)>=(ki//bs) for kb,ki in coords(lens)]
                                 for qb,qi in coords(lens,qlens)],dtype=torch.bool)
            for dtype in [torch.float32,torch.bfloat16]:
                m=attention.create_na_block_causal_mask(shape(lens),shape(qlens),bs,dtype,device)[0,0]
                assert torch.equal(m==0,oracle)
                assert torch.all(m[~oracle]==torch.finfo(dtype).min)
                mask_cells+=m.numel()
                mask_rows.append({'block':bs,'K':lens,'Q':qlens,'dtype':str(dtype),
                                  'cells':m.numel(),'allowed':int(oracle.sum())})
assert len(mask_rows)==48

two_l_rows=[];two_l_cells=0;flex_predicate_cells=0
import torch.nn.attention.flex_attention as flex_module
original_create=flex_module.create_block_mask
def capture_mask(mask_mod,**kwargs): return mask_mod,kwargs
for bs in [1,2,4]:
    for lens in [[2*bs],[bs,3*bs]]:
        for full in [True,False]:
            # Oracle coordinates use semantic copy labels rather than flat offsets.
            keys=[(b,c,i) for b,L in enumerate(lens) for c in ['clean','noisy'] for i in range(L)]
            queries=keys if full else [(b,'noisy',i) for b,L in enumerate(lens) for i in range(L)]
            def allow(q,k):
                qb,qc,qi=q;kb,kc,ki=k
                if qb!=kb:return False
                if qc=='clean':return kc=='clean' and ki//bs<=qi//bs
                return (kc=='clean' and ki//bs<qi//bs) or (kc=='noisy' and ki//bs==qi//bs)
            oracle=torch.tensor([[allow(q,k) for k in keys] for q in queries],dtype=torch.bool)
            K=[2*L for L in lens];Q=K if full else lens
            for dtype in [torch.float32,torch.bfloat16]:
                m=attention.create_2l_block_causal_mask(shape(K),shape(Q),lens,bs,dtype,device)[0,0]
                assert torch.equal(m==0,oracle)
                two_l_cells+=m.numel()
                two_l_rows.append({'block':bs,'lengths':lens,'full_Q':full,'dtype':str(dtype),
                                   'cells':m.numel(),'allowed':int(oracle.sum())})
            # Execute the upstream closure on every real index; this is not a Flex kernel test.
            flex_module.create_block_mask=capture_mask
            try:
                predicate,options=attention.create_2l_flex_block_mask(shape(K),shape(Q),lens,bs,device)
            finally:
                flex_module.create_block_mask=original_create
            flex_keys=[(b,c,i) for b,L in enumerate(lens) for c in ['noisy','clean'] for i in range(L)]
            flex_queries=flex_keys if full else [(b,'noisy',i) for b,L in enumerate(lens) for i in range(L)]
            fq=torch.arange(len(flex_queries)).unsqueeze(1);fk=torch.arange(len(flex_keys)).unsqueeze(0)
            actual=predicate(torch.tensor(0),torch.tensor(0),fq,fk)
            expected=torch.tensor([[allow(q,k) for k in flex_keys] for q in flex_queries],dtype=torch.bool)
            assert torch.equal(actual,expected)
            flex_predicate_cells+=actual.numel()

invalid=[]
for name,K,Q,bs in [('zero_block',[2],[2],0),('negative_block',[2],[2],-1),
                    ('Q_larger_than_K',[1,1],[3,1],1),('length_batch_mismatch',[2],[2,2],1)]:
    try:
        m=attention.create_na_block_causal_mask(shape(K),shape(Q),bs,torch.float32,device)[0,0]
        all_blocked=(m!=0).all(dim=-1)
        invalid.append({'case':name,'outcome':'returned_mask','all_blocked_rows':int(all_blocked.sum()),
            'all_blocked_softmax':torch.softmax(m,dim=-1)[all_blocked].tolist()})
    except Exception as exc:
        invalid.append({'case':name,'outcome':'exception','type':type(exc).__name__,'message':str(exc)})

counts={'encode_calls':0,'decode_calls':0,'block_forwards':0}
def hook(*unused): counts['block_forwards']+=1
def encode(model,ids): counts['encode_calls']+=1; return model.encode(ids)
def decode(model,z,K,Q,update=False):
    counts['decode_calls']+=1
    return model.decode(z,shape(K),shape(Q),update_kv=update)
config=dict(vocab_size=32,encoder_num_blocks=2,decoder_num_blocks=2,dim=16,ffn_dim=32,
            latent_dim=4,patch_size=1,num_heads=4,block_size=1,block_causal=True,
            dropout=0.,attn_dropout=0.,init_std=.05)
torch.manual_seed(341)
vae=vae_mod.ColaTextVAEModel(cfg_mod.ColaTextVAEConfig(**config)).eval()
for block in list(vae.encoder.blocks)+list(vae.decoder.blocks):block.register_forward_hook(hook)
ids=[torch.tensor([1,2,3,4]),torch.tensor([5,6,7,8,9,10])]
checks=[]
with torch.no_grad():
    enc=encode(vae,ids)
    assert enc.latent_dists is not None
    for latent,distribution in zip(enc.latents_list,enc.latent_dists):assert torch.equal(latent,distribution.mode())
    singles=[encode(vae,[x]).latents_list[0] for x in ids]
    batch_delta=max((a-b).abs().max().item() for a,b in zip(enc.latents_list,singles))
    assert batch_delta<2e-6
    checks.append({'case':'encoder_batch_isolation','max_abs_difference':batch_delta})
    altered=[ids[0].clone(),ids[1].clone()];altered[0][2:]=torch.tensor([14,15]);altered[1][:]=torch.tensor([16,17,18,19,20,21])
    altered_enc=encode(vae,altered)
    prefix_delta=(enc.latents_list[0][:2]-altered_enc.latents_list[0][:2]).abs().max().item()
    assert prefix_delta<2e-6
    checks.append({'case':'encoder_future_and_other_sample_invariance','max_abs_difference':prefix_delta})
    latent=torch.cat(enc.latents_list)
    vae.set_kv_cache(False)
    full=decode(vae,latent,[4,6],[4,6])
    prefix=torch.cat([enc.latents_list[0][:2],enc.latents_list[1][:3]])
    suffix=torch.cat([enc.latents_list[0][2:],enc.latents_list[1][3:]])
    vae.set_kv_cache(True)
    pre=decode(vae,prefix,[2,3],[2,3],True)
    tail=decode(vae,suffix,[4,6],[2,3],True)
    reconstructed=torch.cat([pre[:,0:2],tail[:,0:2],pre[:,2:5],tail[:,2:5]],dim=1)
    cache_delta=(full-reconstructed).abs().max().item()
    assert cache_delta<2e-6
    checks.append({'case':'decoder_full_vs_cached_two_samples','max_abs_difference':cache_delta,
                   'cache_lengths':[list(x.shape[0] for x in b._k_cache) for b in vae.decoder.blocks]})
    vae.set_kv_cache(False)
    assert all(b._k_cache is None for b in vae.decoder.blocks)
    shifted=latent.clone();shifted[2:]+=torch.tensor([3.,-2.,1.,4.])
    changed=decode(vae,shifted,[4,6],[4,6])
    delta=(full[:,:2]-changed[:,:2]).abs().max().item();assert delta<2e-6
    checks.append({'case':'decoder_future_and_other_sample_invariance','max_abs_difference':delta})
    # Current HF config uses block_causal=True. This contrasting option is a boundary probe.
    loose=dict(config,block_causal=False,causal=True)
    leaky=vae_mod.ColaTextVAEModel(cfg_mod.ColaTextVAEConfig(**loose)).eval()
    leaky.load_state_dict(vae.state_dict())
    for block in list(leaky.encoder.blocks)+list(leaky.decoder.blocks):block.register_forward_hook(hook)
    a=encode(leaky,ids).latents_list[0]
    other_only=[ids[0],altered[1]]
    b=encode(leaky,other_only).latents_list[0]
    delta=(a-b).abs().max().item();assert delta>1e-6
    checks.append({'case':'causal_flag_without_block_mask_does_not_isolate_samples',
                   'max_abs_difference':delta,'released_checkpoint_affected':False})

sources=[]
for name in ['attention_utils.py','configuration_cola_vae.py','modeling_cola_vae.py']:
    p=P/name;b=p.read_bytes();sources.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
payload={'status':'passed','torch':torch.__version__,'transformers':transformers.__version__,
    'einops':einops.__version__,'dependency_environment_installs':0,
    'device':'cpu','source_scope':sources,'NA_conditions':len(mask_rows),'NA_cells':mask_cells,
    'two_L_conditions':len(two_l_rows),'two_L_cells':two_l_cells,
    'flex_predicate_cells':flex_predicate_cells,'flex_kernel_executed':False,
    'mask_cases':mask_rows,'two_L_cases':two_l_rows,'invalid_mask_inputs':invalid,
    'tiny_VAE_config':config,'random_parameters':sum(p.numel() for p in vae.parameters()),
    'tiny_VAE_checks':checks,'neural_counts':counts,'pretrained_weight_downloads':0,
    'training_steps':0,'DiT_neural_forwards':0,'scope':'Reviewed real mask functions and tiny random VAE; no Cola checkpoint inference.'}
OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({k:payload[k] for k in ['status','NA_conditions','NA_cells','two_L_conditions','two_L_cells',
    'flex_predicate_cells','random_parameters','neural_counts']},ensure_ascii=False))
