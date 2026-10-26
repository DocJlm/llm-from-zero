"""CPU checks of pinned, read functions; real model components are never loaded.

AST nodes are taken from ignored source snapshots and checked by hash. The resize
pixel operation and model forwards are explicitly replaced with diagnostic spies.
No upstream source body is copied into this repository's published implementation.
"""
from pathlib import Path
from types import SimpleNamespace as NS, MethodType
from itertools import product
from typing import List, Tuple, Optional, Dict, Any
import ast
import copy
import hashlib
import json
import math
import random
import sys
import numpy as np
import torch
from torch.nn.attention.flex_attention import and_masks, or_masks

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name/'code'
out=D/(sys.argv[1] if len(sys.argv)>1 else 'source-checks-v1.json')
assert out.parent.resolve()==D.resolve() and not out.exists()
torch.set_num_threads(1)
rows=[]
for name in ['acquisition.json','acquisition-support.json']:
    rows.extend(json.loads((D/name).read_bytes())['files'])
for row in rows:
    raw=(R/row['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row['sha256']
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==row['git_blob_sha1']

extracted=[]
env={'torch':torch,'np':np,'math':math,'random':random,'nn':torch.nn,
     'and_masks':and_masks,'or_masks':or_masks,'tqdm':lambda iterator,**kw:iterator}
def load(rel,qualname):
    text=(C/rel).read_text('utf-8');body=ast.parse(text).body
    node=None
    for name in qualname.split('.'):
        node=next(x for x in body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name==name)
        body=node.body
    # Executing these read definitions has no network, data loader, or CUDA entrypoint.
    unit=ast.Module(body=ast.parse('from __future__ import annotations').body+[copy.deepcopy(node)],type_ignores=[])
    exec(compile(ast.fix_missing_locations(unit),str(C/rel),'exec'),env)
    segment=ast.get_source_segment(text,node)
    extracted.append({'source':rel,'symbol':qualname,'lines':[node.lineno,node.end_lineno],
                      'source_segment_sha256':hashlib.sha256(segment.encode()).hexdigest()})
    return env[node.name]

utils='data/data_utils.py';bagel='modeling/bagel/bagel.py'
dense=load(utils,'prepare_attention_mask_per_sample')
sparse=load(utils,'create_sparse_mask')
patchify=load(utils,'patchify')
pos_extra=load(utils,'get_flattened_position_ids_extrapolate')
pos_interp=load(utils,'get_flattened_position_ids_interpolate')
load(utils,'len2weight')
groups=[]
def add(name,evidence,scope):
    groups.append({'name':name,'status':'passed','evidence':evidence,'scope':scope})
def sparse_matrix(docs,lens,modes):
    callback=sparse(docs,lens,modes,'cpu')
    n=sum(docs);q=torch.arange(n)[:,None];k=torch.arange(n)[None,:]
    return callback(torch.tensor(0),torch.tensor(0),q,k)
def reference(lens,modes):
    slots=[(i,m) for i,(l,m) in enumerate(zip(lens,modes)) for _ in range(l)]
    return torch.tensor([[(k<=q or (gi==gj and mi in ('full','noise')))
                         and not (mj=='noise' and gi!=gj)
                         for k,(gj,mj) in enumerate(slots)] for q,(gi,mi) in enumerate(slots)])

fig=json.loads((R/'research/seed-vision-reports-v1/check-inputs.json').read_bytes())
diagram_cells=0
for mode,modes in [('a',['causal','noise','full','full','causal','noise']),('b',['causal','full','causal','full'])]:
    spec=fig[f'bagel_p31_mask_{mode}'];lens=[end-start for _,start,end in spec['groups_type_start_stop']]
    expected=torch.tensor([[c=='1' for c in row] for row in spec['manual_rows']])
    assert torch.equal(dense(lens,modes).isfinite(),expected)
    assert torch.equal(sparse_matrix([14],lens,modes),expected)
    diagram_cells+=expected.numel()
add('paper_diagrams_against_actual_mask_functions',{'diagrams':2,'cells_each_implementation':diagram_cells},
    'Pinned dense function and sparse predicate evaluated on CPU; no FlexAttention GPU kernel or full Transformer run.')

cases=cells=0
for count in range(1,4):
    for lens in product([1,2],repeat=count):
        for modes in product(['causal','full','noise'],repeat=count):
            ref=reference(lens,modes)
            assert torch.equal(dense(lens,modes).isfinite(),ref)
            assert torch.equal(sparse_matrix([sum(lens)],lens,modes),ref)
            cases+=1;cells+=ref.numel()
assert cases==258
rng=random.Random(6314);packed_cases=64;packed_cells=0
for _ in range(packed_cases):
    doc_lens=[];all_lens=[];all_modes=[];blocks=[]
    for __ in range(2):
        lens=[rng.randint(1,3) for ___ in range(rng.randint(1,4))]
        modes=[rng.choice(['causal','full','noise']) for ___ in lens]
        blocks.append(reference(lens,modes));doc_lens.append(sum(lens));all_lens.extend(lens);all_modes.extend(modes)
    # Dedicated padding document, as the read packer does.
    doc_lens.append(3);all_lens.append(3);all_modes.append('causal');blocks.append(torch.ones(3,3,dtype=torch.bool).tril())
    expected=torch.block_diag(*blocks)
    actual=sparse_matrix(doc_lens,all_lens,all_modes)
    assert torch.equal(actual,expected)
    packed_cells+=actual.numel()
add('legal_mask_space_and_packed_document_isolation',{'single_document_cases':cases,'single_document_cells':cells,'two_document_plus_pad_cases':packed_cases,'packed_cells':packed_cells},
    'Finite legal positive split lengths and matching mode lists. Tests predicate semantics and separate padding document, not compiled kernels, malformed input rejection, or all possible lengths.')

# Original packing methods with controlled tiny tensors instead of a data loader.
DataConfig=load('data/dataset_base.py','DataConfig')
status_fn=load('data/dataset_base.py','PackedDataset.set_sequence_status')
pack_fn=load('data/dataset_base.py','PackedDataset.pack_sequence')
to_tensor=load('data/dataset_base.py','PackedDataset.to_tensor')
cfg=DataConfig({},text_cond_dropout_prob=0,vit_cond_dropout_prob=0,vae_cond_dropout_prob=0,max_latent_size=64)
packer=NS(data_config=cfg,bos_token_id=100,eos_token_id=101,start_of_image=102,end_of_image=103,
          use_flex=True,get_flattened_position_ids=pos_extra,max_num_tokens=64)
packer.set_sequence_status=MethodType(status_fn,packer)
class TransformStub:
    def __init__(self,stride,h,w):self.stride=stride;self.h=h;self.w=w
    def __call__(self,image):return torch.zeros(3,self.h,self.w)
builder=NS(transform=TransformStub(16,16,32),vit_transform=TransformStub(14,14,28),tokenizer=NS(encode=lambda t:[11]))
for method in ['_init_data','_add_text','_add_image','_add_video']:
    setattr(builder,method,MethodType(load('data/interleave_datasets/interleave_t2i_dataset.py','InterleavedBaseIterableDataset.'+method),builder))
sample=builder._init_data()
builder._add_text(sample,'prompt',False,False)
builder._add_image(sample,None,True,True,True,False)
builder._add_text(sample,'answer',True,False)
np.random.seed(6314)
state=pack_fn(packer,copy.deepcopy(sample),status_fn(packer))
assert state['split_lens']==[3,4,4,4,3] and state['attn_modes']==['causal','noise','full','full','causal']
assert state['packed_label_ids']==[11,101]
assert state['ce_loss_indexes']==[15,16]
assert state['mse_loss_indexes']==[4,5]
assert len(state['packed_timesteps'])==4 and all(math.isinf(t) and t<0 for t in state['packed_timesteps'][2:])
assert torch.equal(torch.sigmoid(torch.tensor(state['packed_timesteps'][2:])),torch.zeros(2))
assert state['packed_position_ids'][3:7]==[3]*4 and state['packed_position_ids'][7:11]==[3]*4
data=to_tensor(packer,copy.deepcopy(state))
assert data['sequence_length']==18 and data['sample_lens']==[18,46]
assert data['split_lens']==[3,4,4,4,3,46]
video_results=[]
for n in [1,2,3]:
    video=builder._init_data();builder._add_video(video,[None]*n,list(range(0,2*n,2)),True,False,False)
    np.random.seed(6314)
    video_state=pack_fn(packer,video,status_fn(packer))
    expected_mode='noise' if n==1 else 'full'
    assert video_state['attn_modes']==[expected_mode]
    assert video_state['split_lens']==[4*n]
    assert len(set(video_state['packed_timesteps']))==1
    video_results.append({'frames':n,'mode':expected_mode,'split_length':4*n,'shared_raw_time':True})
add('real_plan_builder_and_packer',{'image_split_lens':state['split_lens'],'image_modes':state['attn_modes'],'CE_labels':state['packed_label_ids'],'CE_indexes':state['ce_loss_indexes'],'MSE_indexes':state['mse_loss_indexes'],'video_groups':video_results,'real_and_pad_lengths':data['sample_lens']},
    'Original builder/packing methods, synthetic transformed tensors and one-token tokenizer. No dataset files, VAE, image preprocessing pixels, worker iteration or training. Single-frame group has no frame_delta and gets noise mode in this version.')

image=torch.arange(3*4*6).reshape(3,4,6)
actual=patchify(image,2)
manual=torch.tensor([[image[c,y+dy,x+dx].item() for dy in range(2) for dx in range(2) for c in range(3)]
                     for y in range(0,4,2) for x in range(0,6,2)])
assert torch.equal(actual,manual) and actual.shape==(6,12)
assert pos_extra(28,42,14,4).tolist()==[0,1,2,4,5,6]
assert pos_interp(28,42,14,4).tolist()==[0,1,2,8,9,10]
oversize=pos_extra(1024,1024,16,32)
assert int(oversize.max())>=32*32
proper=pos_extra(1024,1024,16,64)
assert int(proper.max())==4095 and len(proper.unique())==4096
add('patch_order_and_position_table_capacity',{'patch_shape':list(actual.shape),'extrapolate':[0,1,2,4,5,6],'interpolate_bucket_ids':[0,1,2,8,9,10],'grid64_tokens':len(proper),'max_index_with_wrong_side32':int(oversize.max())},
    'Actual small tensor functions; explains need for max_latent_size64 at1024/16. Interpolate is bucket selection here, not continuous interpolation of pixels or embeddings.')

class ResizeSpy:
    @staticmethod
    def resize(img,size,interpolation,antialias):return tuple(reversed(size))
env['F']=ResizeSpy;env['InterpolationMode']=NS(BICUBIC='BICUBIC-spy')
Resize=load('data/transforms.py','MaxLongEdgeMinShortEdgeResize')
square=Resize(1024,512,16,512*512)(NS(size=(1024,1024)))
wide=Resize(1024,512,16,14*14*9*1024)(NS(size=(1000,100)))
rounded=Resize(1000,256,16,10**9)(NS(size=(1000,500)))
rounded_up=Resize(1001,256,16,10**9)(NS(size=(1001,500)))
assert square==(256,256) and square[0]*square[1]==65536
assert max(wide)<=1024 and min(wide)<512
assert max(rounded)==992 and max(rounded_up)==1008
add('resize_dimension_policy',{'budget262144_square1024_output':square,'wide1000x100_output':wide,'non_stride_aligned_max1000_output':rounded,'non_stride_aligned_max1001_output':rounded_up},
    'Original resize arithmetic with F.resize spy: no resampled pixels. Area ratio shrinks both dimensions, short-side goal may lose to long-side cap, and arbitrary non-stride-aligned cap can round upward. Public preset1024/16 and980/14 are aligned; the last counterexample is constructed.')

generate_image=load(bagel,'Bagel.generate_image')
base_args={'packed_text_ids':torch.tensor([102,103]),'packed_text_indexes':torch.tensor([0,3]),
 'packed_init_noises':torch.tensor([[2.,3.],[4.,5.]]),'packed_vae_position_ids':torch.tensor([0,1]),
 'packed_vae_token_indexes':torch.tensor([1,2]),'packed_seqlens':torch.tensor([4]),
 'packed_position_ids':torch.zeros(4,dtype=torch.long),'packed_indexes':torch.arange(4),
 'past_key_values':None,'key_values_lens':torch.tensor([0]),'packed_key_value_indexes':torch.tensor([],dtype=torch.long)}
integrations=[]
for shift,interval,n in [(1.,(.4,1.),50),(3.,(.4,1.),50),(1.,(.5,1.),5)]:
    trace=[];target=torch.tensor([[1.,1.],[2.,2.]])
    velocity=base_args['packed_init_noises']-target
    def constant_flow(**kw):
        trace.append({'t':float(kw['timestep'][0]),'text_scale':kw['cfg_text_scale'],'image_scale':kw['cfg_img_scale']})
        return velocity
    stub=NS(language_model=NS(model=NS()),_forward_flow=constant_flow)
    result=generate_image(stub,**base_args,num_timesteps=n,timestep_shift=shift,cfg_interval=interval,cfg_text_scale=4,cfg_img_scale=2)
    assert len(trace)==n-1 and torch.allclose(result[0],target,atol=2e-6,rtol=0)
    assert all(trace[i]['t']>trace[i+1]['t'] for i in range(len(trace)-1))
    guided=sum(x['text_scale']==4 for x in trace)
    integrations.append({'shift':shift,'interval':interval,'time_points':n,'Euler_updates':len(trace),'guided_updates':guided,'max_endpoint_error':float((result[0]-target).abs().max())})
assert [r['guided_updates'] for r in integrations]==[30,41,2]
add('actual_image_integrator_with_analytic_velocity',integrations,
    'Pinned integrator method executed with constant analytic velocity replacing all model inference; no generated image/quality claim, model weights or TaylorSeer. Confirms grid-point count, sign, shifted-time CFG and open lower endpoint.')

flow=load(bagel,'Bagel._forward_flow')
vectors={'full':torch.tensor([[3.,4.],[0.,2.]]),'text':torch.tensor([[1.,1.],[0.,1.]]),'img':torch.tensor([[2.,0.],[1.,0.]])}
calls=[]
def forward_stub(**kw):
    name=kw['past_key_values'];calls.append(name)
    sequence=torch.zeros(4,2);sequence[[1,2]]=vectors[name]
    return NS(packed_query_sequence=sequence)
model_stub=NS(hidden_size=2,use_moe=False,
 language_model=NS(model=NS(embed_tokens=lambda ids:torch.zeros(len(ids),2),enable_taylorseer=False),forward_inference=forward_stub),
 latent_pos_embed=lambda ids:torch.zeros(len(ids),2),time_embedder=lambda t:torch.zeros(len(t),2),
 vae2llm=lambda x:x,llm2vae=lambda x:x)
flow_args={k:v for k,v in base_args.items() if k not in ['packed_init_noises']}
flow_args.update(x_t=torch.zeros(2,2),timestep=torch.ones(2),past_key_values='full',cfg_text_past_key_values='text',cfg_img_past_key_values='img')
def manual_cfg(text_scale,img_scale,kind,minimum):
    v=vectors['full'];t=vectors['text'];i=vectors['img']
    if text_scale<=1:return v
    text=t+text_scale*(v-t)
    def norm(x):return torch.norm(x) if kind=='global' else torch.norm(x,dim=-1,keepdim=True)
    if kind=='text_channel':
        text=text*(torch.norm(v,dim=-1,keepdim=True)/(torch.norm(text,dim=-1,keepdim=True)+1e-8)).clamp(min=minimum,max=1.)
        return i+img_scale*(text-i) if img_scale>1 else text
    guided=i+img_scale*(text-i) if img_scale>1 else text
    return guided*(norm(v)/(norm(guided)+1e-8)).clamp(min=minimum,max=1.)
guidance=[]
for st,si,kind,minimum in [(1,1,'global',0),(1,2,'global',0),(4,1,'global',1),(4,2,'global',1),(4,2,'global',0),(4,2,'channel',0),(4,2,'text_channel',0)]:
    calls.clear();result=flow(model_stub,**flow_args,cfg_text_scale=st,cfg_img_scale=si,cfg_renorm_type=kind,cfg_renorm_min=minimum)
    assert torch.allclose(result,manual_cfg(st,si,kind,minimum),atol=1e-6,rtol=0)
    guidance.append({'text_scale':st,'image_scale':si,'renorm':kind,'minimum':minimum,'forward_spy_calls':list(calls),'velocity':result.tolist()})
assert guidance[0]['velocity']==guidance[1]['velocity'] and guidance[1]['forward_spy_calls']==['full','img']
assert guidance[3]['velocity']!=guidance[4]['velocity']
add('actual_CFG_combination_with_explicit_forward_spies',guidance,
    'Original _forward_flow arithmetic with supplied artificial velocities, zero embeddings and no neural model. Image-only guidance is computed then unused when text_scale<=1 in this fixed version; global/channel/text_channel have different normalization locations.')

generate_text=load(bagel,'Bagel.generate_text')
text_results=[]
for limit,predictions in [(3,[1,1,1]),(3,[3]),(1,[1])]:
    queue=list(predictions);forward_calls=[]
    def fake_text_forward(**kw):
        forward_calls.append(1);return NS(past_key_values=kw['past_key_values'],packed_query_sequence=torch.zeros(1,1))
    def fake_head(x):
        logits=torch.full((1,4),-100.);logits[0,queue.pop(0)]=100.;return logits
    lm=NS(model=NS(embed_tokens=lambda ids:torch.zeros(len(ids),1)),forward_inference=fake_text_forward,lm_head=fake_head)
    stub=NS(language_model=lm,use_moe=False)
    result=generate_text(stub,past_key_values=NS(),packed_key_value_indexes=torch.tensor([0]),key_values_lens=torch.tensor([1]),
      packed_start_tokens=torch.tensor([0]),packed_query_position_ids=torch.tensor([1]),max_length=limit,end_token_id=3)
    text_results.append({'max_length':limit,'predictions':predictions,'returned_tokens_including_BOS':result[:,0].tolist(),'forward_spy_calls':len(forward_calls)})
assert [r['returned_tokens_including_BOS'] for r in text_results]==[[0,1,1],[0],[0]]
add('custom_text_loop_budget_and_stop',text_results,
    'Original loop with artificial logits, no tokenizer or language model; demonstrates BOS-inclusive returned budget and EOS stopping. Not HF generate() or generation_config sampling.')

# Independent arithmetic counterexamples derived from the read training loop.
x=torch.tensor(0.,requires_grad=True)
micro_losses=[(x-0)**2,(x-2)**2]
mean_of_means=(micro_losses[0]+micro_losses[1])/2
window_token_mean=(micro_losses[0]+3*micro_losses[1])/4
g_micro=torch.autograd.grad(mean_of_means,x,retain_graph=True)[0]
g_window=torch.autograd.grad(window_token_mean,x)[0]
assert g_micro.item()==-2 and g_window.item()==-3
rank_loss_sums=[0.,24.];rank_counts=[1,3]
rank_scaled=[2*s/sum(rank_counts) for s in rank_loss_sums]
assert sum(rank_scaled)/2==6
trace=[]
for micro in range(6):
    step=micro//2;updated=(micro+1)%2==0;saved=step>0 and step%1==0
    trace.append({'micro':micro,'curr_step':step,'optimizer_boundary':updated,'save_condition':saved})
assert trace[2]['save_condition'] and not trace[2]['optimizer_boundary']
add('training_reduction_and_checkpoint_boundary_counterexamples',{'micro_mean_gradient':g_micro.item(),'whole_window_token_gradient':g_window.item(),'within_micro_global_rank_mean':6,'constructed_accum2_saveEvery1_trace':trace},
    'Original analytic fixture and autograd only, derived from read loop; no upstream training, optimizer step, FSDP or checkpoint execution. Rank normalization within a microbatch can be correct while unequal microbatch aggregation changes the objective.')

payload={'status':'passed','groups':len(groups),'results':groups,'source_functions_executed':extracted,
 'runtime':{'python':sys.version,'torch':torch.__version__,'numpy':np.__version__,'device':'cpu'},
 'source_checks_kind':'exact_AST_definitions_with_documented_controlled_spies','whole_upstream_modules_imported':0,
 'neural_model_forwards':0,'model_or_API_calls':0,'pretrained_weight_downloads':0,'training_runs':0,
 'optimizer_steps':0,'GPU_runs':0,'distributed_runs':0,'upstream_checkpoint_runs':0,
 'dependency_installs':0,'paid_cloud_usage':0,'source_snapshots_committed':False}
with out.open('x',encoding='utf-8',newline='\n') as f:json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'status':'passed','groups':len(groups),'exact_source_definitions_executed':len(extracted),
 'mask_cases':2+cases+packed_cases,'Euler_updates_for50':[r['Euler_updates'] for r in integrations[:2]],
 'guided_updates_shift1_and3':[r['guided_updates'] for r in integrations[:2]],'neural_model_forwards':0}))
