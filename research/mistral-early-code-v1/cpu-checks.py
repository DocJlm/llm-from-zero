"""Bounded CPU checks of read definitions. No weights, CUDA, installs or training."""
from pathlib import Path
from types import ModuleType, SimpleNamespace
from collections import Counter
from typing import List, Tuple, Optional
import ast, dataclasses, hashlib, inspect, json, logging, math, sys
import torch
from torch import nn
import torch.nn.functional as F

if not __debug__: raise RuntimeError('Run with assertions enabled.')
torch.set_num_threads(2)
torch.manual_seed(42)
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references/mistral-early-code-v1'
OUT=D/'cpu-checks-v1.json';assert not OUT.exists()
loaded=[];checks=[];calls=Counter()

def add(name,**data): checks.append({'name':name,'passed':True,**data})
def call(name,fn,*args,**kwargs):
    calls[name]+=1
    return fn(*args,**kwargs)
def assert_close(a,b,tol=2e-6):
    torch.testing.assert_close(a,b,atol=tol,rtol=tol)
def load(rel,names,extras=None):
    path=S/rel;raw=path.read_bytes();tree=ast.parse(raw.decode('utf8'))
    module=ModuleType('mistral_check_'+str(len(loaded)))
    sys.modules[module.__name__]=module
    ns=module.__dict__
    ns.update({'torch':torch,'nn':nn,'F':F,'dataclass':dataclasses.dataclass,'dataclasses':dataclasses,
        'List':List,'Tuple':Tuple,'Optional':Optional,'math':math,'json':json,'logging':logging,'Path':Path,
        'Serializable':type('SerializableContractOnly',(),{})})
    if extras:ns.update(extras)
    selected=[]
    for name in names:
        if '.' in name:
            cls,method=name.split('.')
            parent=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls)
            node=next(x for x in parent.body if isinstance(x,ast.FunctionDef) and x.name==method)
        else:
            node=next(x for x in tree.body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name==name)
        selected.append(node)
        loaded.append({'source':rel,'definition':name,'lines':[node.lineno,node.end_lineno],
            'file_sha256':hashlib.sha256(raw).hexdigest(),'method_body_modified':False})
    future=ast.parse('from __future__ import annotations\n').body
    exec(compile(ast.Module(body=future+selected,type_ignores=[]),str(path),'exec'),ns)
    return ns

repo=json.loads((D/'acquired-code.json').read_bytes())
hf=[json.loads(s) for s in (D/'hf-acquired.jsonl').read_text('utf8').splitlines()]
images=json.loads((D/'acquired-images.json').read_bytes())
for row in repo+hf+images:
    b=(R/row['path']).read_bytes()
    assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
    if 'blob_sha' in row:assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['blob_sha']
add('source_identity',records=len(repo+hf+images),distinct_repository_files=len({x['sha256'] for x in repo}))

c7=json.loads((S/'hf/Mistral-7B-v0.1/config.json').read_bytes())
cm=json.loads((S/'hf/Mixtral-8x7B-v0.1/config.json').read_bytes())
assert c7['sliding_window']==4096 and cm['sliding_window'] is None
assert c7['rope_theta']==10000 and cm['rope_theta']==1000000
assert c7['max_position_embeddings']==cm['max_position_embeddings']==32768
assert cm['num_experts_per_tok']==2 and cm['num_local_experts']==8
add('pinned_config_contracts',window=[4096,None],theta=[10000,1000000],position_configuration=32768,
    original_training_context_7B_from_prior_report=8192,training_recipe_not_inferred_from_config=True)

r7=load('mistral7b-release/mistral/rope.py',['precompute_freqs_cis','apply_rotary_emb'])
rm=load('mixtral-initial-support/mistral/rope.py',['precompute_freqs_cis','apply_rotary_emb'])
one=load('mistral7b-release/one_file_ref.py',['repeat_kv','_reshape_for_broadcast','apply_rotary_emb','precompute_freqs_cis'])
rope_cases=0
for theta in [10000.,1000000.]:
    f=r7['precompute_freqs_cis'](4,24,theta)
    assert_close(f,rm['precompute_freqs_cis'](4,24,theta))
    for positions in [torch.arange(5),torch.arange(9,14)]:
        q=torch.randn(2,5,4,4);k=torch.randn(2,5,2,4)
        a,b=one['apply_rotary_emb'](q,k,f[positions])
        aa,bb=rm['apply_rotary_emb'](q.reshape(10,4,4),k.reshape(10,2,4),f[positions].repeat(2,1))
        assert_close(a.reshape_as(aa),aa);assert_close(b.reshape_as(bb),bb)
        assert_close(a.square().sum(-1),q.square().sum(-1))
        # Independent real-coordinate multiplication using source frequencies.
        qpair=q.reshape(2,5,4,2,2)
        cs=f[positions].real[None,:,None,:];sn=f[positions].imag[None,:,None,:]
        expected=torch.stack([qpair[...,0]*cs-qpair[...,1]*sn,qpair[...,0]*sn+qpair[...,1]*cs],dim=-1).flatten(-2)
        assert_close(a,expected);rope_cases+=1
assert not torch.allclose(r7['precompute_freqs_cis'](4,20)[10],r7['precompute_freqs_cis'](4,20)[10%3])
add('RoPE_absolute_positions',cases=rope_cases,three_and_four_dimensional_agree=True,cache_modulo_is_not_position=True)

small=load('mistral7b-release/mistral/model.py',['ModelArgs','repeat_kv','FeedForward','RMSNorm','Attention'],
    {'apply_rotary_emb':r7['apply_rotary_emb']})
k=torch.arange(12,dtype=torch.float32).reshape(3,2,2);v=-k
kr,vr=small['repeat_kv'](k,v,2,1)
assert torch.equal(kr[:,0],k[:,0]) and torch.equal(kr[:,1],k[:,0]) and torch.equal(kr[:,2],k[:,1]) and torch.equal(kr[:,3],k[:,1])
k4,v4=one['repeat_kv'](k[None],v[None],2)
assert torch.equal(k4[0],kr) and torch.equal(v4[0],vr)
add('GQA_mapping',query_heads=4,kv_heads=2,groups=[0,0,1,1])

# Original Transformer.forward, invoked with a capture-only layer instead of a network.
capture=load('mistral7b-release/one_file_ref.py',['Transformer.forward'])
mask_records=[]
class CaptureLayer(nn.Module):
    def forward(self,h,freqs,positions,mask):
        mask_records.append(None if mask is None else mask.clone());return h
for w in [1,3,5]:
    fake=SimpleNamespace(args=SimpleNamespace(sliding_window=w),tok_embeddings=nn.Embedding(20,4),
        freqs_cis=one['precompute_freqs_cis'](4,20),layers=[CaptureLayer()],norm=nn.Identity(),output=nn.Identity())
    call('Transformer.forward_capture_layer',capture['forward'],fake,torch.arange(8)[None],torch.arange(8))
    allowed=torch.isfinite(mask_records[-1])
    assert allowed[-1].sum().item()==w+1
add('single_file_window_boundary',windows=[1,3,5],prefill_visible_counts=[2,4,6],cache_capacities=[1,3,5],
    source='one_file_ref.py diagonal=-W; no original full Transformer construction or backend call')

class MaskRecord:
    def __init__(self,kind,args):self.kind=kind;self.args=args;self.window=None
    def make_local_attention(self,w):self.window=w;return self
    def make_local_attention_from_bottomright(self,w):self.window=w;return self
def factory(kind):
    class Factory:
        @staticmethod
        def from_seqlens(*args,**kwargs):return MaskRecord(kind,{'positional':args,**kwargs})
    return Factory
cache_ns=load('mistral7b-release/mistral/cache.py',
    ['RotatingCacheInputMetadata','interleave_list','unrotate','CacheView','RotatingBufferCache'],
    {'AttentionBias':MaskRecord,'BlockDiagonalCausalMask':factory('first'),
     'BlockDiagonalMask':factory('subsequent'),'BlockDiagonalCausalWithOffsetPaddedKeysMask':factory('decode')})
Cache=cache_ns['RotatingBufferCache'];unrotate=cache_ns['unrotate']
phases=[]
for w in [1,3,5]:
    cache=Cache(2,3,w,1,2).to('cpu',torch.float32)
    cache.cache_k.fill_(float('nan'));cache.cache_v.fill_(float('nan'))
    counts=[0,0];history=[[],[]]
    for phase,lengths in enumerate([[w+2,2],[2,1],[1,1]]):
        md=cache.get_input_metadata(lengths)
        expected_positions=[p for old,n in zip(counts,lengths) for p in range(old,old+n)]
        assert md.positions.tolist()==expected_positions
        assert md.mask.kind==['first','subsequent','decode'][phase]
        current=[torch.tensor([[100*b+p,100*b+p+.5] for p in range(counts[b],counts[b]+n)],dtype=torch.float32).reshape(n,1,2)
                 for b,n in enumerate(lengths)]
        keys=torch.cat(current)
        view=cache.get_view(0,md)
        if md.prefill:
            before=[]
            for b in range(2):
                before += history[b][-w:]+current[b].tolist()
            actual,_=view.interleave_kv(keys,-keys)
            assert_close(actual,torch.tensor(before).reshape(-1,1,2))
        view.update(keys,-keys);cache.update_seqlens(lengths)
        for b,n in enumerate(lengths):
            counts[b]+=n;history[b]+=current[b].tolist()
            assert_close(unrotate(cache.cache_k[0,b],counts[b]),torch.tensor(history[b][-w:]).reshape(-1,1,2))
        phases.append({'window':w,'phase':phase,'positions':md.positions.tolist(),'cache_positions':md.cache_positions.tolist(),
                       'cached_elements':md.cached_elements.tolist(),'mask_kind':md.mask.kind,'mask_window':md.mask.window})
add('cache_metadata_and_storage',phases=phases,phase_count=len(phases),actual_xformers_mask_materialization=False,
    scope='Original metadata/index-copy/unrotation; mask classes are call-recording doubles only')

failures=[]
try:cache.get_input_metadata([1])
except AssertionError:failures.append('batch_change_without_reset')
else:raise AssertionError('Expected batch mismatch')
cache.reset();md=cache.get_input_metadata([2]);assert md.positions.tolist()==[0,1]
cache.kv_seqlens=torch.tensor([0,2])
try:cache.get_input_metadata([1,1])
except AssertionError:failures.append('mixed_zero_nonzero_start')
else:raise AssertionError('Expected incompatible initial positions')
add('cache_batch_contracts',rejected=failures,reset_restarts_absolute_position=True)

moe=load('mixtral-initial-support/mistral/moe.py',['MoeArgs','MoeLayer'])
mix=load('mixtral-initial-support/mistral/model.py',
    ['ModelArgs','SimpleInputMetadata','repeat_kv','Attention','FeedForward','RMSNorm','TransformerBlock','Transformer'],
    {'MoeArgs':moe['MoeArgs'],'MoeLayer':moe['MoeLayer'],'precompute_freqs_cis':rm['precompute_freqs_cis'],
     'apply_rotary_emb':rm['apply_rotary_emb']})
args=mix['ModelArgs'](dim=4,n_layers=2,head_dim=2,hidden_dim=6,n_heads=2,n_kv_heads=1,
    norm_eps=1e-5,vocab_size=16,max_batch_size=3,moe=moe['MoeArgs'](8,2))
experts=[mix['FeedForward'](args) for _ in range(8)]
gate=nn.Linear(4,8,bias=False)
layer=moe['MoeLayer'](experts,gate,args.moe)
moe_errors=[]
for n in [0,1,7,9]:
    x=torch.randn(n,4)
    actual=call('MoeLayer.modular',layer,x)
    expected=torch.zeros_like(x)
    ids=torch.topk(x@gate.weight.T,2,dim=-1).indices
    for row in range(n):
        chosen=ids[row].tolist()
        weights=torch.softmax((x[row]@gate.weight.T)[chosen].float(),0)
        for weight,index in zip(weights,chosen):
            e=experts[index]
            first=x[row]@e.w1.weight.T
            value=(first*torch.sigmoid(first))*(x[row]@e.w3.weight.T)
            expected[row]+=weight*(value@e.w2.weight.T)
    assert_close(actual,expected)
    moe_errors.append({'tokens':n,'max_abs_error':0. if n==0 else (actual-expected).abs().max().item()})
add('Top2_original_dispatch',cases=moe_errors,includes_empty_token_and_empty_expert_inputs=True)

moe_one=load('mixtral-initial-support/moe_one_file_ref.py',['MoeLayer'])
layer_one=moe_one['MoeLayer'](experts,gate,args.moe)
x=torch.randn(2,3,4)
a=call('MoeLayer.one_file',layer_one,x)
b=call('MoeLayer.modular',layer,x.reshape(6,4)).reshape_as(a)
assert_close(a,b)
add('MoE_batch_layout',shape=list(a.shape),flattened_reference_agrees=True)

x=torch.randn(5,4)
ff=mix['FeedForward'](args);norm=mix['RMSNorm'](4,eps=1e-5)
a=call('FeedForward',ff,x);hidden=x@ff.w1.weight.T
assert_close(a,((hidden*torch.sigmoid(hidden))*(x@ff.w3.weight.T))@ff.w2.weight.T)
b=call('RMSNorm',norm,x)
assert_close(b,x*torch.rsqrt(x.float().square().mean(-1,keepdim=True)+1e-5))
add('SwiGLU_and_RMSNorm',random_small_blocks=True,backward_or_optimizer_steps=0)

big=mix['ModelArgs'](dim=4096,n_layers=32,head_dim=128,hidden_dim=14336,n_heads=32,n_kv_heads=8,
    norm_eps=1e-5,vocab_size=32000,max_batch_size=1,moe=moe['MoeArgs'](8,2))
with torch.device('meta'):big_model=mix['Transformer'](big)
assert all(p.device.type=='meta' for p in big_model.parameters())
total=sum(p.numel() for p in big_model.parameters())
expert_numel=sum(p.numel() for p in big_model.layers['0'].feed_forward.experts[0].parameters())
active=total-32*6*expert_numel
assert total==46702792704 and active==12879925248
add('original_meta_parameter_inventory',total=total,active_convention=active,expert=expert_numel,
    shared_embedding_tables_included_in_active_convention=True,materialized_weights=False,forward_calls=0)
del big_model

pa=dataclasses.replace(args,n_layers=5)
parts=[]
with torch.device('meta'):
    whole=mix['Transformer'](pa)
    whole_count=sum(p.numel() for p in whole.parameters())
    for ranks in [1,2,3]:
        models=[mix['Transformer'](pa,pipeline_rank=i,num_pipeline_ranks=ranks) for i in range(ranks)]
        keys=[list(m.layers.keys()) for m in models]
        assert sorted(int(k) for group in keys for k in group)==list(range(5))
        assert sum(sum(p.numel() for p in m.parameters()) for m in models)==whole_count
        parts.append({'ranks':ranks,'layer_keys':keys})
add('pipeline_partition_metadata',partitions=parts,communications_executed=False,microbatching_tested=False)

spy=[]
def attention_spy(q,k,v,bias):
    spy.append({'q_shape':list(q.shape),'k_shape':list(k.shape),'bias_is_none':bias is None})
    return torch.zeros_like(q)
mix['memory_efficient_attention']=attention_spy
attn=mix['Attention'](args)
md=mix['SimpleInputMetadata'].from_seqlens([2,3],torch.device('cpu'))
assert md.positions.tolist()==[0,1,0,1,2]
call('Attention.with_noop_backend',attn,torch.randn(5,4),rm['precompute_freqs_cis'](2,3,1000000)[md.positions],None)
assert spy[-1]['bias_is_none']
add('uncached_attention_callsite',observed=spy[-1],positions=md.positions.tolist(),
    scope='No-op backend spy, not xformers or a causal model forward; generation normally supplies cache')

gen7=load('mistral7b-release/main.py',['sample_top_p','sample','generate'],{'RotatingBufferCache':Cache})
genm=load('mixtral-initial-support/main.py',['sample_top_p','sample','generate'],{'RotatingBufferCache':Cache})
class TokenizerDouble:
    def encode(self,s,bos=True):return ([1] if bos else [])+[int(x) for x in s.split()]
    def decode(self,x):return ' '.join(map(str,x))
class LogitDouble:
    def __init__(self,window):
        self.args=SimpleNamespace(vocab_size=16,sliding_window=window,n_layers=1,max_batch_size=2,n_kv_heads=1,head_dim=2)
        self.device=torch.device('cpu');self.dtype=torch.float32;self.n_local_layers=1;self.calls=[]
    def eval(self):return self
    def forward(self,ids,cache=None,seqlens=None):
        self.calls.append({'tokens':ids.tolist(),'seqlens':seqlens,'window':cache.sliding_window})
        z=torch.zeros((len(ids),16));z[:,2]=4;return z
generated=[]
for label,ns,window in [('7B',gen7,3),('Mixtral',genm,None)]:
    model=LogitDouble(window)
    result,lp=call('generate.controlled_logit_double',ns['generate'],['3 4','5 6 7'],model,TokenizerDouble(),max_tokens=2,temperature=0)
    assert [list(map(int,s.split()))[-2:] for s in result]==[[2,2],[2,2]]
    assert [len(x) for x in lp]==[4,5]
    ref=torch.log_softmax(torch.tensor([0.,0.,4.]+[0.]*13),0)
    for tokens,values in zip([[3,4,2,2],[5,6,7,2,2]],lp):
        assert all(abs(value-ref[token].item())<1e-7 for token,value in zip(tokens,values))
    assert model.calls[0]['window']==(3 if window is not None else 6)
    generated.append({'source':label,'outputs':result,'logprob_lengths':list(map(len,lp)),
        'cache_window':model.calls[0]['window'],'EOS_like_id_2_does_not_stop':True})
add('generation_budget_and_logprobs',cases=generated,all_logits_from_double=True,pretrained_tokenizer_used=False)

unequal=[]
for label,ns,window in [('7B',gen7,3),('Mixtral',genm,None)]:
    model=LogitDouble(window)
    try:ns['generate'](['3 4 5','2 3 4 5 6 7 8 9'],model,TokenizerDouble(),max_tokens=0,temperature=0,chunk_size=3)
    except AssertionError:unequal.append({'source':label,'successful_chunks_before_rejection':len(model.calls)})
    else:raise AssertionError('Expected exhausted short prompt')
assert all(x['successful_chunks_before_rejection']==2 for x in unequal)
add('unequal_chunk_limit',rejected=unequal,not_a_model_failure=True)

try:genm['generate']([],None,None,max_tokens=0)
except TypeError as e:missing=str(e)
else:raise AssertionError('Expected required temperature argument')
assert 'temperature' in missing
testtree=ast.parse((S/'mixtral-initial-support/test_generate.py').read_text('utf8'))
oldcalls=[x for x in ast.walk(testtree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='generate']
assert len(oldcalls)==4 and all('temperature' not in [k.arg for k in x.keywords] for x in oldcalls)
add('same_commit_test_signature',error=missing,source_test_calls_missing_argument=4,full_upstream_tests_executed=False)

probs=torch.tensor([[.6,.3,.1]])
original=probs.clone()
for label,ns in [('7B',gen7),('Mixtral',genm)]:
    assert ns['sample_top_p'](probs,0).item()==0
    samples=ns['sample_top_p'](probs.repeat(100,1),.65)
    assert set(samples.flatten().tolist())<={0,1}
    assert torch.equal(probs,original)
    assert ns['sample'](torch.tensor([[1.,4.,2.],[3.,0.,1.]]),0,.8).tolist()==[1,0]
    try:ns['sample_top_p'](probs,1.1)
    except AssertionError:pass
    else:raise AssertionError('Invalid top-p accepted')
add('sampling_contracts',sources=2,zero_temperature_greedy=True,invalid_p_rejected=True,not_a_distribution_quality_estimate=True)

tree=ast.parse((S/'mixtral-initial-support/moe_one_file_ref.py').read_text('utf8'))
function=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='generate')
loop=next(x for x in function.body if isinstance(x,ast.For) and isinstance(x.target,ast.Name) and x.target.id=='cur_pos')
assert ast.unparse(loop.iter)=='range(min_prompt_len, max_tokens)'
assert len(range(5,8))==3 and len(range(8))==8
add('one_file_generation_budget_distinction',source_loop=ast.unparse(loop.iter),min_prompt_len=5,budget_argument=8,
    one_file_iterations=3,modular_new_token_iterations=8,CUDA_generator_not_executed=True)

assert len(checks)==18
result={'passed':True,'groups':len(checks),'checks':checks,'loaded_definitions':loaded,
    'loaded_source_files':len({x['source'] for x in loaded}),'root_call_counts':dict(calls),
    'environment':{'python':sys.version,'torch':torch.__version__,'device':'cpu','threads':2},
    'substitutions':['Unimplemented Serializable base only for dataclass construction, never deserialization',
        'xformers masks replaced by argument-recording factories, never materialized',
        'One Attention call uses no-op backend spy', 'Three historical Transformer.forward calls use capture-only layers',
        'Generation control uses integer tokenizer and fixed-logit doubles'],
    'full_neural_model_forwards':0,'pretrained_weights_loaded':0,'checkpoint_tensors_downloaded':0,
    'GPU_calls':0,'training_steps':0,'backward_calls':0,'distributed_communications':0,
    'whole_package_integration_tested':False,'upstream_test_suite_executed':False,'paper_scores_reproduced':False}
with OUT.open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'loaded_definitions':len(loaded),'root_call_counts':dict(calls),
                  'full_neural_model_forwards':0,'GPU_calls':0}))
