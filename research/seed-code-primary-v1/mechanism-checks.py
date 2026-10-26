"""Original finite teaching examples and fixed config checks, not model benchmarks."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import hashlib,json,math
from jinja2 import StrictUndefined,TemplateError,__version__ as jinja_version
from jinja2.sandbox import ImmutableSandboxedEnvironment
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-code-primary-v1/supplements'
checks={}
def record(name,obj): checks[name]=obj
def mae(y,p):return sum(abs(a-b) for a,b in zip(y,p))/len(y)
def macro_mae(y,p,classes):
    groups=[[abs(a-b) for a,b in zip(y,p) if a==c] for c in classes]
    if any(not x for x in groups):raise ValueError('declared score class has no samples')
    return sum(sum(x)/len(x) for x in groups)/len(groups)
y=[0]+[8]*9;p=[4]+[8]*9
assert mae(y,p)==.4 and macro_mae(y,p,[0,8])==2
try:macro_mae(y,p,range(11))
except ValueError:empty_rejected=True
else:raise AssertionError('empty classes silently accepted')
record('sample_vs_class_mae',{'truth':y,'prediction':p,'micro':.4,'macro_observed_two_classes':2,'eleven_declared_classes_rejected':empty_rejected})
y=[4,6];a=[5,5];b=[3,7]
assert mae(y,a)==mae(y,b)==1
wrong=lambda p:sum((v>=5)!=(t>=5) for v,t in zip(p,y))
assert (wrong(a),wrong(b))==(1,0)
record('same_mae_different_filter',{'truth':y,'a':a,'b':b,'mae_each':1,'threshold_inclusive':5,'mistakes':[1,0]})
# Authored data: a style-biased teacher ranks two correct but terse files below two wrong, documented files.
files=[{'id':'a','teacher':9,'correct':False,'style':'docstring'}, {'id':'b','teacher':8,'correct':False,'style':'docstring'}, {'id':'c','teacher':3,'correct':True,'style':'terse'}, {'id':'d','teacher':2,'correct':True,'style':'terse'}]
selected=[x for x in files if x['teacher']>=7]
assert len(selected)==2 and sum(x['correct'] for x in selected)==0
record('teacher_score_is_not_correctness',{'authored_files':files,'selected_ids':[x['id'] for x in selected],'selected_correct':0,'all_correct':2,'claim':'hypothetical labels, not an executed teacher model'})
# Character splits, deliberately including inside identifiers and Unicode; not BPE tokenization.
fim=[];count=0
for original in ['return price * count\n','温度 = temperature + 1\n']:
    for i in range(len(original)+1):
        for j in range(i,len(original)+1):
            prefix,middle,suffix=original[:i],original[i:j],original[j:]
            assert prefix+middle+suffix==original
            if middle and 0<i<j<len(original):
                prompt='<[fim-suffix]>'+suffix+'<[fim-prefix]>'+prefix+'<[fim-middle]>'
                assert prompt.endswith('<[fim-middle]>')
            count+=1
    i=original.index('temperature')+4 if 'temperature' in original else original.index('price')+2
    j=i+2
    fim.append({'original':original,'prefix':original[:i],'middle':original[i:j],'suffix':original[j:]})
record('character_fim',{'split_pairs_checked':count,'examples':fim,'bpe_or_model_runs':0})
def lev(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]
        for j,cb in enumerate(b,1):cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(ca!=cb)))
        prev=cur
    return prev[-1]
words=[''.join(t) for n in range(5) for t in product('ab',repeat=n)]
for a in words:
    for b in words:
        d=lev(a,b);assert abs(len(a)-len(b))<=d<=max(len(a),len(b));assert d==lev(b,a);assert (d==0)==(a==b)
assert lev('ab','acb')==1 and lev('ab','ab')==0
record('edits_can_cancel',{'trajectory':['ab','acb','ab'],'edit_operations':2,'endpoint_distance':0,'distance_pairs_checked':len(words)**2})
# Exact marginal consistency of absorbing-mask forward transition on 3 positions.
transition_cases=0
for gs in [F(0),F(1,4),F(1,2),F(3,4)]:
    for gt in [F(0),F(1,4),F(1,2),F(3,4),F(1)]:
        if gt<=gs:continue
        keep=(1-gt)/(1-gs);newmask=(gt-gs)/(1-gs);assert keep+newmask==1
        for target in product([0,1],repeat=3):
            actual=F(0)
            for state in product([0,1],repeat=3):
                prob=F(1)
                for s,t in zip(state,target):
                    prob*=gs if s else 1-gs
                    prob*=F(t==1) if s else (newmask if t else keep)
                actual+=prob
            expected=F(1)
            for t in target:expected*=gt if t else 1-gt
            assert actual==expected;transition_cases+=1
record('absorbing_mask_transition',{'three_position_target_cases':transition_cases,'conditional_boundary':'unmasked conditional not evaluated at gamma_s=1; mask stays absorbed'})
trajectory=['ab','ab','ac'];pairs=[lev(a,b) for a in trajectory for b in trajectory]
assert pairs.count(0)==5
mean_reciprocal=(F(1)+F(1,3))/2;reciprocal_mean=1/((F(1)+F(3))/2)
assert mean_reciprocal==F(2,3) and reciprocal_mean==F(1,2)
record('trajectory_reciprocal_undefined',{'trajectory':trajectory,'zero_distance_ordered_pairs':5,'total_pairs':9,'finite_reciprocal_expectation':None,'positive_distance_example':[1,3],'mean_reciprocal':'2/3','reciprocal_mean':'1/2','claim':'source Eq11 needs an unspecified exclusion or regularization, not reproduced'})
costs=[]
for k,forward in [(4,2),(8,5)]:
    blocks=4;length=128;block=32;prefill=8;verify=10
    diffusion=blocks*k*forward;ar=length*1
    costs.append({'tokens':length,'block':block,'iterations_per_block':k,'hypothetical_ms_per_forward':forward,'prefill_ms':prefill,'verifier_ms':verify,'denoise_ms':diffusion,'ar_decode_ms':ar,'total_diffusion_ms':diffusion+prefill+verify,'total_ar_ms':ar+prefill+verify,'relative_end_to_end':(ar+prefill+verify)/(diffusion+prefill+verify),'predicted_positions':blocks*k*block})
assert [x['total_diffusion_ms'] for x in costs]==[50,178]
record('parallel_is_not_free',{'synthetic_cost_assumptions_not_measurements':costs})
# Configuration arithmetic: no model allocation and no tensor bytes.
cfg=json.loads((C/'Base/config.json').read_text());idx=json.loads((C/'Base/model.safetensors.index.json').read_text())
h=cfg['hidden_size'];kv=cfg['num_key_value_heads']*(h//cfg['num_attention_heads']);ff=cfg['intermediate_size'];v=cfg['vocab_size']
per_layer=2*h*h+2*h*kv+3*h*ff+2*h
params=2*v*h+cfg['num_hidden_layers']*per_layer+h
counterfactual=2*v*h+36*per_layer+h
assert params==8250462208 and counterfactual==9122910208 and 2*params==idx['metadata']['total_size']
assert len(idx['weight_map'])==291
record('config_and_index',{'public_layers':32,'paper_layers':36,'per_layer':per_layer,'public_config_parameters':params,'counterfactual_36_layer_parameters':counterfactual,'index_total_bytes':idx['metadata']['total_size'],'bf16_bytes_agree':True,'weights_read':False})
# Run fixed template strings as data in a sandbox. Does not instantiate a tokenizer/model.
env=ImmutableSandboxedEnvironment(undefined=StrictUndefined)
def fail(s):raise TemplateError(s)
env.globals['raise_exception']=fail
templates={v:json.loads((C/v/'tokenizer_config.json').read_text()) for v in ['Base','Instruct','Reasoning','Reasoning-bf16']}
assert 'chat_template' not in templates['Base']
successful_renders=0
def render(variant,msg,gen=True):
    global successful_renders
    t=templates[variant]
    result=env.from_string(t['chat_template']).render(messages=msg,add_generation_prompt=gen,bos_token=t['bos_token'],eos_token=t['eos_token'])
    successful_renders+=1
    return result
u=[{'role':'user','content':'  修复边界条件。  '}]
instruct=render('Instruct',u);reason=render('Reasoning',u)
assert 'system\n' in instruct and 'system\n' not in reason
assert '<[begin▁of▁sentence]>user\n修复边界条件。<[end▁of▁sentence]>' in reason
assert reason.endswith('<[begin▁of▁sentence]>assistant\n') and '<think>' not in reason
assert reason==render('Reasoning-bf16',u)
system=render('Instruct',[{'role':'system','content':'只返回代码'},*u]);assert 'You are an AI programming assistant' not in system
assert not render('Instruct',u,False).endswith('assistant\n')
bad=[[],[{'role':'system','content':'x'},*u],[{'role':'assistant','content':'x'}],u+u]
errors=[]
for variant in ['Reasoning','Reasoning-bf16']:
    for msg in bad:
        try:render(variant,msg)
        except (TemplateError,IndexError) as e:errors.append({'variant':variant,'roles':[m['role'] for m in msg],'error':str(e)})
        else:raise AssertionError('expected template failure')
oddtool=render('Reasoning',[*u,{'role':'tool','content':'tool-text'}])
assert 'tool\ntool-text' in oddtool
assert successful_renders==6
record('fixed_template_rendering',{'jinja2':jinja_version,'successful_renders':successful_renders,'expected_errors':errors,'instruct_with_default_system':instruct,'instruct_with_explicit_system':system,'reasoning':reason,'odd_tool_role_passes_upstream_template':True,'caller_must_validate_roles':True,'tokenization_or_model_inference':False})
counts=[26924,10194,10187,10185,10179,10165,10161,10112,10110,10110,10053,10051,10049,10020,9951,9938,9422,9379,9156,8845,6875]
assert sum(counts)==222066
arith={'table17_files':sum(counts),'training_trillion_tokens':1+4+.4+.6,'sqrt10_reduced_lr':3e-4/math.sqrt(10),'canitedit_gain_percentage_points':float(F('54.3')-F('50.5')),'reported_blog_gain':4.8,'LCB_gain':float(F('53.6')-F('39.0')),'medium_window_gains':[float(F(a)-F(b)) for a,b in [('65.8','39.6'),('59.2','38.7'),('57.5','39.3')]],'NCB_en_unweighted_hypothesis':(45.7+38.6)/2,'NCB_en_source':38.6,'speed_increase_423_percent_ratio':5.23}
assert arith['canitedit_gain_percentage_points']==3.8
out={'status':'passed','authored_counterexamples':checks,'source_arithmetic':arith,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_calls':0,'training_runs':0,'upstream_benchmark_runs':0,'hardware_benchmark_runs':0}
(D/'mechanism-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'status':'passed','groups':len(checks),'source_arithmetic':arith,'template_errors':len(errors),'model_calls':0},ensure_ascii=False))
