"""CPU checks: exact finite probability and reviewed upstream control flow.

No model weights, learned logits, training, speed or quality claims. Upstream AST
functions are used unchanged; model/cache objects are explicit test doubles.
"""
from pathlib import Path
import ast, hashlib, json, math, sys, platform, itertools
from fractions import Fraction as Q
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.venv-dense/Lib/site-packages'))
import numpy as np
import torch
import torch.nn.functional as F
from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment
torch.set_num_threads(1)
torch.manual_seed(20261026)
D=Path(__file__).resolve().parent
C=ROOT/'.references/stable-diffcoder-primary-v1'
OUT=D/sys.argv[1]
OUT.mkdir(exist_ok=False)
results={}

def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

# Independently enumerate Bernoulli masks and the uniform fallback.
probability=[]
for B in (1,2,4,8):
    for p in sorted({Q(1,B),Q(1,2),Q(1)}):
        raw={};forced={}
        for bits in itertools.product((0,1),repeat=B):
            m=sum(bits);mass=p**m*(1-p)**(B-m)
            raw[bits]=mass
            if m:forced[bits]=forced.get(bits,Q(0))+mass
            else:
                for i in range(B):
                    one=tuple(int(j==i) for j in range(B))
                    forced[one]=forced.get(one,Q(0))+mass/B
        assert sum(raw.values())==sum(forced.values())==1
        q0=raw[(0,)*B];before=sum(sum(b)*v for b,v in raw.items());after=sum(sum(b)*v for b,v in forced.items())
        assert q0==(1-p)**B and before==B*p and after==B*p+q0
        assert all(sum(b)>0 or not v for b,v in forced.items())
        inclusion=[sum(v for b,v in forced.items() if b[i]) for i in range(B)]
        assert inclusion==[p+q0/B]*B
        probability.append({'block':B,'mask_rate':str(p),'zero_before_fallback':str(q0),'expected_before':str(before),'expected_after':str(after),'position_inclusion':str(inclusion[0]),'weighted_fixed_loss_factor':str(inclusion[0]/p)})
# Integral from polynomial expansion, independent of the closed forms.
def integral_no_mask(B,lo,hi):
    return sum(Q(math.comb(B,k)*(-1)**k,k+1)*(hi**(k+1)-lo**(k+1)) for k in range(B+1))
integrated=[]
for B in (1,2,4,8,32):
    a=Q(1,B)
    plain=integral_no_mask(B,Q(0),Q(1))
    clipped=a*(1-a)**B+integral_no_mask(B,a,Q(1))
    expected=B*(a*a+(1-a*a)/2)
    assert plain==Q(1,B+1)
    assert clipped==Q(2,B+1)*(1-a)**B
    assert expected==Q(B,2)+Q(1,2*B)
    integrated.append({'block':B,'uniform_zero':str(plain),'clipped_zero':str(clipped),'clipped_expected':str(expected),'fallback_expected':str(expected+clipped)})
save('mask-probability.json',{'finite_cases':probability,'integrals':integrated,'scope':'Exact probability, not training measurements'})

def entropy(p):return -sum(x*math.log2(x) for x in p if x)
hx=entropy([.95,.05]);conditional=entropy([.5,.5]);average=.9*0+.1*conditional
assert conditional>hx>average
context={'counts':{'X0_Y0':90,'X0_Y1':5,'X1_Y1':5},'H_X':hx,'H_X_given_Y1':conditional,'H_X_given_Y_average':average,'candidate_epsilon':.2,'K_prior':1,'K_given_Y1':2,'hidden_assignment_example':[{'a':1,'b':2,'target':3,'probability':.5},{'a':3,'b':4,'target':7,'probability':.5}],'lesson':'Expected conditional entropy decreases; a particular observation can increase it. A masked target 7 need not be mislabeled.'}
save('conditional-evidence.json',context)

class TraceCache:
    """Append/crop length and token identity only; no numerical KV tensors."""
    def __init__(self):self.tokens=[]
    def crop(self,n):self.tokens=self.tokens[:n]

class ForwardDouble:
    def __init__(self,mode='normal',strict=True):
        self.device=torch.device('cpu');self.mode=mode;self.strict=strict
        self.generation_config=SimpleNamespace();self.calls=[]
    def __call__(self,ids,attention_mask=None,past_key_values=None,use_cache=True,cache_position=None,**kw):
        if len(self.calls)>80:raise RuntimeError('trace guard: more than 80 calls')
        cache=past_key_values if past_key_values is not None else TraceCache()
        before=len(cache.tokens);pos=list(range(before,before+ids.shape[1])) if cache_position is None else cache_position.tolist()
        width=attention_mask.shape[-1]
        entry={'positions':pos,'input':ids[0].tolist(),'cache_before':before,'mask_shape':list(attention_mask.shape)}
        self.calls.append(entry)
        if self.strict:
            assert pos==list(range(before,before+ids.shape[1])),f'cache position mismatch: {entry}'
            assert width==before+ids.shape[1],f'KV/mask width mismatch: {entry}'
        cache.tokens.extend(ids[0].tolist())
        logits=torch.full((1,ids.shape[1],16),-10.,dtype=torch.float64)
        for j,p in enumerate(pos):
            target=6+p%5
            if self.mode=='eos' and p==6:target=2
            if self.mode=='mask':target=5
            if self.mode=='low':logits[0,j,:]=0.;logits[0,j,target]=.01*(1+j)
            else:logits[0,j,target]=10.+j/10
        entry['cache_after']=len(cache.tokens)
        return SimpleNamespace(logits=logits,past_key_values=cache)

def load_reviewed(rel,keep):
    p=C/rel;tree=ast.parse(p.read_text(encoding='utf-8'))
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in keep]
    assert {n.name for n in nodes}==set(keep)
    env={'torch':torch,'np':np,'F':F,'LlamaForCausalLM':ForwardDouble,'DynamicCache':TraceCache,'GenerationConfig':SimpleNamespace}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)
    return env

up=load_reviewed('hf/Base/modeling_stable_diffcoder.py',['StableDiffcoderForCausalLM'])['StableDiffcoderForCausalLM']
old=load_reviewed('hf/Base-old/generation_utils.py',['add_gumbel_noise','get_num_transfer_tokens','make_block_causal_mask','generate_block','get_transfer_index'])
mask=up()._make_block_causal_mask(11,4,dtype=torch.float64)[0,0]
for q in range(11):
    for k in range(11):assert torch.isfinite(mask[q,k]).item()==(k//4<=q//4)
assert set(mask[torch.isfinite(mask)].tolist())=={1.}
logits=torch.arange(11,dtype=torch.float64).repeat(11,1)/10
zero=mask.clone();zero[torch.isfinite(zero)]=0
assert torch.allclose(F.softmax(logits+mask,-1),F.softmax(logits+zero,-1),atol=1e-15)
old_bool=old['make_block_causal_mask'](11,4)[0,0]
assert old_bool.all() # Helper default bool converts -inf to True; generation explicitly passes bf16.
save('attention-mask.json',{'finite_matrix':torch.isfinite(mask).int().tolist(),'cells_checked':121,'allowed_additive_value':1,'row_constant_softmax_equivalent_to_zero':True,'old_helper_bool_default_all_true':True,'generation_uses_bfloat16_not_bool':True})

traces=[]
for prompt_len in range(9):
    for budget in (4,8,16):
        model=up();prompt=torch.full((1,prompt_len),12,dtype=torch.long)
        out,nfe=model.generate_block(prompt,steps=budget,gen_length=8,block_length=4,threshold=None)
        expected=torch.tensor([[6+p%5 for p in range(prompt_len,prompt_len+8)]])
        assert torch.equal(out[:,prompt_len:],expected)
        assert torch.equal(out[:,:prompt_len],prompt)
        assert nfe==len(model.calls)-int(prompt_len>=4)
        traces.append({'case':'normal','prompt_length':prompt_len,'budget':budget,'output':out.tolist(),'reported_nfe':nfe,'total_forward_calls':len(model.calls),'trace':model.calls})
for threshold in (0.,.95,1.):
    model=up(mode='low')
    out,nfe=model.generate_block(torch.tensor([[12,12,12,2,12]]),steps=8,gen_length=8,block_length=4,threshold=threshold,eos_id=2)
    assert out.shape[1]==13 and not (out[:,5:]==5).any()
    traces.append({'case':'threshold','threshold':threshold,'reported_nfe':nfe,'total_forward_calls':len(model.calls),'output':out.tolist(),'trace':model.calls})
model=up(mode='eos');prompt=torch.tensor([[12,12,12,2,12]])
out,nfe=model.generate_block(prompt,steps=8,gen_length=8,block_length=4,threshold=None,eos_id=2)
assert out.tolist()==[[12,12,12,2,12,6,2,2]]
traces.append({'case':'generated_eos','output':out.tolist(),'reported_nfe':nfe,'trace':model.calls})
negative=[]
def error_case(name,call,expected):
    try:call()
    except expected as e:negative.append({'case':name,'exception':type(e).__name__,'message':str(e)})
    else:raise AssertionError(name+' did not raise')
error_case('batch2',lambda:up().generate_block(torch.tensor([[1],[1]]),steps=8,gen_length=8,block_length=4),AssertionError)
error_case('length_not_multiple',lambda:up().generate_block(torch.tensor([[12]]),steps=8,gen_length=7,block_length=4),AssertionError)
error_case('steps_not_divisible',lambda:up().generate_block(torch.tensor([[12]]),steps=3,gen_length=8,block_length=4),AssertionError)
error_case('unknown_generation_kwarg',lambda:up().generate(torch.tensor([[12]]),max_new_tokens=8),TypeError)
error_case('threshold_too_few_steps_leaves_unfinished_cache',lambda:up(mode='low').generate_block(torch.tensor([[12,12,12,12]]),steps=2,gen_length=8,block_length=4,threshold=.95),AssertionError)
model=up(mode='mask');out,nfe=model.generate_block(torch.tensor([[12,12,12,12]]),steps=4,gen_length=4,block_length=4,threshold=None)
assert (out[:,4:]==5).all()
negative.append({'case':'mask_token_selected_returns_unfilled_single_block','output':out.tolist(),'reported_nfe':nfe,'trace':model.calls})
model=up();out,nfe=model.generate_block(torch.tensor([[12,12,12,12,5]]),steps=8,gen_length=8,block_length=4,threshold=None)
assert out[0,4].item()!=5
negative.append({'case':'mask_id_in_partial_prompt_is_overwritten','output':out.tolist(),'trace':model.calls})
# Old code: use permissive cache double to isolate loop bugs, not claim numerical generation.
error_case('old_short_prompt_unbound_cache',lambda:old['generate_block'](ForwardDouble(strict=False),torch.tensor([[12]]),steps=8,gen_length=8,block_length=4,threshold=None),UnboundLocalError)
model=ForwardDouble(strict=False)
out,nfe=old['generate_block'](model,torch.tensor([[12,12,12,12,12]]),steps=8,gen_length=8,block_length=4,threshold=None)
assert out[0,-1].item()==5
negative.append({'case':'old_unaligned_prompt_final_mask_unprocessed','output':out.tolist(),'reported_nfe':nfe,'total_forward_calls':len(model.calls),'trace':model.calls})
save('control-flow.json',{'upstream_class_methods_executed_unchanged':True,'neural_forward':False,'cache':'length/token trace double','passing_traces':traces,'negative_cases':negative})

# Configuration equality and the exact Jinja template; no tokenizer model downloaded.
configs=[json.loads((C/'hf'/v/'config.json').read_text()) for v in ('Base','Instruct','Base-old','Instruct-old')]
assert configs[0]==configs[1] and configs[2]==configs[3]
diffkeys=sorted(k for k in configs[0] if configs[0].get(k)!=configs[2].get(k))
tc=json.loads((C/'hf/Instruct/tokenizer_config.json').read_text(encoding='utf-8'))
env=SandboxedEnvironment(undefined=StrictUndefined);tmpl=env.from_string(tc['chat_template'])
rendered=[]
for messages in ([{'role':'user','content':'  return x  '}],[{'role':'system','content':'自定义'},{'role':'user','content':'写函数'}],[{'role':'tool','content':'123'}],[{'role':'assistant','content':'先答'}],[{'role':'user','content':'a'},{'role':'user','content':'b'}]):
    txt=tmpl.render(messages=messages,bos_token=tc['bos_token'],eos_token=tc['eos_token'],add_generation_prompt=True)
    rendered.append({'messages':messages,'rendered':txt})
assert 'system\n' in rendered[0]['rendered']
assert rendered[1]['rendered'].count('system\n')==1
assert 'tool\n123' in rendered[2]['rendered']
template_errors=[]
for messages in ([],[{'role':'user','content':None}],[{'role':'user'}]):
    try:txt=tmpl.render(messages=messages,bos_token=tc['bos_token'],eos_token=tc['eos_token'],add_generation_prompt=True)
    except Exception as e:template_errors.append({'input':messages,'exception':type(e).__name__})
    else:template_errors.append({'input':messages,'rendered':txt})
save('config-template.json',{'base_instruct_config_equal':True,'old_new_changed_keys':diffkeys,'tokenizer_max_length':32768,'model_context':8192,'successful_template_renders':rendered,'boundary_renders':template_errors,'no_tokenizer_encoding_executed':True})

save('summary.json',{'python':platform.python_version(),'torch':torch.__version__,'numpy':np.__version__,'paper_probability_cases':len(probability),'schedule_integrals':len(integrated),'attention_cells':121,'normal_generation_traces':27,'threshold_traces':3,'generated_eos_traces':1,'negative_cases':len(negative),'neural_models_executed':0,'weights_downloaded':0,'note':'Checks of finite math, small CPU tensors and actual reviewed control flow with test doubles; not an inference compatibility or model quality result.'})
lock={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.json'))}
save('checksums.json',lock)
print(json.dumps(json.loads((OUT/'summary.json').read_text()),ensure_ascii=False,indent=2))
