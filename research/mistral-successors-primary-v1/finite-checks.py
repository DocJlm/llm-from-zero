"""Original bounded arithmetic: no upstream execution, pretrained weights or training."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import hashlib,json,math,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
def read(p):return json.loads(p.read_bytes())
def require(ok,message):
 if not ok:raise ValueError(message)
def ident(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
checks=[]
def record(name,**data):checks.append({'name':name,'passed':True,**data})
require(__debug__,'run without -O')
cells=read(D/'selected-cells.json');tables={x['name']:x for x in cells['report_tables']+cells['blog_tables']}
counts={}
for label in ['report_tables','blog_tables']:
 count=0
 for table in cells[label]:
  require(all(len(row)==len(table['columns']) for row in table['rows'].values()),'table shape '+table['name'])
  for row in table['rows'].values():
   for x in row:
    require(x is None or type(x) in [int,float] and math.isfinite(x),'finite source cell')
    count+=x is not None
  if 'page' in table:
   text=(S/f'ministral3-v1/p{table["page"]:02d}.txt').read_text('utf8')
   present={float(x.replace(',','')) for x in re.findall(r'\b\d[\d,]*(?:\.\d+)?\b',text)}
   require(all(x is None or float(x) in present for row in table['rows'].values() for x in row),'source numeric presence '+table['name'])
 counts[label]=count
require(counts=={'report_tables':186,'blog_tables':266},'selected cell count')
record('selected_cells',**counts,total=452,row_column_provenance='Manual transcription from viewed originals; text presence alone is not a row/column proof.')

def wins(table,left,right):
 pairs=[(a,b) for a,b in zip(tables[table]['rows'][left],tables[table]['rows'][right]) if a is not None and b is not None]
 return {'higher':sum(a>b for a,b in pairs),'equal':sum(a==b for a,b in pairs),'lower':sum(a<b for a,b in pairs),'comparable':len(pairs)}
comparisons=[('base_peers','Ministral3-14B','Gemma3-12B',4,0,1),('base_peers','Ministral3-14B','Qwen3-14B',2,0,3),
 ('base_peers','Ministral3-8B','Qwen3-8B',3,0,2),('base_peers','Ministral3-3B','Qwen3-4B',2,0,3),
 ('reasoning','Ministral3-14B','Qwen3-14B',6,0,0),('reasoning','Ministral3-8B','Qwen3-VL-8B',1,1,4),
 ('reasoning','Ministral3-3B','Qwen3-VL-4B',5,0,1),('nemo-base','NeMo12B','Gemma2-9B',7,0,1),
 ('nemo-base','NeMo12B','Llama3-8B',8,0,0),('ministral2410-base','Ministral3B','Mistral7B',1,0,9),
 ('ministral2410-base','Ministral8B','Llama3.1-8B',9,0,1),('ministral2410-instruct','Ministral8B','Gemma2-9B',5,0,1),
 ('large3-release-base-only','Large3','DeepSeek3.1',4,0,1),('large3-release-base-only','Large3','KimiK2',2,0,3)]
result=[]
for table,left,right,high,equal,low in comparisons:
 x=wins(table,left,right);require((x['higher'],x['equal'],x['lower'])==(high,equal,low),'comparison '+table+left+right)
 result.append({'table':table,'left':left,'right':right,**x})
require(tables['instruct']['rows']['Qwen3-14B-NonThinking'][-1] is None,'N/A preserved')
record('benchmark_exceptions_and_missing_denominators',comparisons=result)

configs={p.parent.name:read(p) for p in (S/'hf').glob('*/config.json')}
inventory={}
for name,c in configs.items():
 d,L,V,H,K=c['hidden_size'],c['num_hidden_layers'],c['vocab_size'],c['num_attention_heads'],c['num_key_value_heads']
 h=c.get('head_dim',d//H);f=c['intermediate_size'];E=c.get('num_local_experts',1);k=c.get('num_experts_per_tok',1)
 shared=(1 if c['tie_word_embeddings'] else 2)*V*d+(2*L+1)*d+L*(2*d*H*h+2*d*K*h)+(L*d*E if E>1 else 0)
 expert=L*3*d*f
 inventory[name]={'resident':shared+E*expert,'active_convention':shared+k*expert,'head_dim':h,
                  'attention_inner':H*h,'embedding_tables':(1 if c['tie_word_embeddings'] else 2)*V*d}
require(inventory['Ministral-8B-Instruct-2410']['resident']==8019808256,'card parameter count')
require(round(inventory['Mixtral-8x22B-v0.1']['resident']/1e9)==141 and round(inventory['Mixtral-8x22B-v0.1']['active_convention']/1e9)==39,'Mixtral rounded counts')
delta=inventory['Mixtral-8x22B-Instruct-v0.1']['resident']-inventory['Mixtral-8x22B-v0.1']['resident']
require(delta==2*(32768-32000)*6144==9437184,'base/instruct vocabulary count')
require(inventory['Mistral-7B-v0.3']['resident']-inventory['Mistral-7B-Instruct-v0.2']['resident']==6291456,'7B vocabulary delta')
record('conditional_parameter_inventory',models=inventory,conditions='Bias-free attention/SwiGLU, two per-layer RMSNorm plus final norm, untied embeddings. Missing head_dim uses legacy d/Q convention; no checkpoint tensors loaded.')

nemo=configs['Mistral-Nemo-Base-2407'];require(nemo['head_dim']==128 and nemo['hidden_size']//nemo['num_attention_heads']==160,'head dimension independent')
card=(S/'hf/Mistral-Nemo-Base-2407/README.md').read_text('utf8');require('14,436' in card and nemo['intermediate_size']==14336,'preserve FFN discrepancy')
minic=configs['Ministral-8B-Instruct-2410'];native=read(S/'hf/Ministral-8B-Instruct-2410/params.json')
require(minic['max_position_embeddings']==32768 and native['max_position_embeddings']==131072,'context fields distinct')
require(minic['layer_types']==['full_attention','sliding_attention','sliding_attention','sliding_attention']*9,'expanded schedule')
require(native['sliding_window']==[None,32768,32768,32768],'native schedule')
card=(S/'hf/Ministral-8B-Instruct-2410/README.md').read_text('utf8')
for needle in ['| Mistral 7B Base  | 26.8              | 32.0','| Llama 3.1 8B Base | ***<u>37.8</u>***          | 42.2','| Llama 3.2 3B | 14.6              | 33.5']:require(needle in card,'pinned baseline cells')
record('source_field_disagreements',nemo_card_FFN=14436,nemo_config_FFN=14336,nemo_explicit_head_dim=128,nemo_wrong_residual_div_heads=160,
 ministral_HF_max_position=32768,ministral_native_max_position=131072,
 baseline_disagreements=[{'cell':'Mistral7B GSM8K','blog':51.3,'card':32.0},{'cell':'Llama3.1 GSM8K','blog':61.7,'card':42.2},
 {'cell':'Llama3.2 HumanEval','blog':29.9,'card':14.6},{'cell':'Llama3.2 GSM8K','blog':37.2,'card':33.5}])

mask_cells=0
for length in range(1,33):
 for w in [1,2,4,8]:
  kinds=['full','local','local','local']*2
  counts_by_layer=[]
  for kind in kinds:
   matrix=[[k<=q and (kind=='full' or q-k<w) for k in range(length)] for q in range(length)]
   count=sum(sum(row) for row in matrix)
   expected=length*(length+1)//2 if kind=='full' else sum(min(q+1,w) for q in range(length))
   require(count==expected,'hybrid causal counts');mask_cells+=length**2;counts_by_layer.append(count)
  # Last layer's self-edge preserves the all-prefix dependency introduced by a full layer.
  reach=[{p} for p in range(length)]
  for kind in kinds:
   reach=[set().union(*(reach[k] for k in range(length) if k<=q and (kind=='full' or q-k<w))) for q in range(length)]
  require(reach[-1]==set(range(length)),'global layer reach')
native_slots=sum(131072 if kind=='full_attention' else 32768 for kind in minic['layer_types'])
kv=native_slots*2*8*128*2
require(F(kv,1024**3)==F(63,8),'hybrid KV GiB')
require(F(kv,36*131072*2*8*128*2)==F(7,16),'hybrid/full ratio')
record('hybrid_attention_and_KV',toy_cells=mask_cells,native_full_layers=9,native_local_layers=27,
 native_128K_B1_BF16_KV_GiB=7.875,all_global_128K_GiB=18.0,HF32K_all_layers_GiB=4.5,
 scope='Boolean dependency and element-count arithmetic; no attention kernel or backend context acceptance tested.')

parent='Small3.1';current='parent-base';cursor=0;trace=[]
for size,n in [(14,30),(8,30),(3,40)]:
 initial=f'{size}-init-from-{current}';short=f'{size}-short';final=f'{size}-long-final'
 trace.append({'size':size,'init_from':current,'teacher':parent,'short_range':[cursor,cursor+n],'final_branch':final})
 cursor+=n;current=short
require([x['init_from'] for x in trace]==['parent-base','14-short','8-short'],'cascade lineage')
require(len({i for x in trace for i in range(*x['short_range'])})==100 and all(x['teacher']==parent for x in trace),'fixed teacher and toy stream')
record('cascade_stage_identity',trace=trace,scope='Immutable stage-name toy, 100 invented data indices; no weights trained and no claim that actual long-stage data overlap is known.')

scores=[F(3,2),F(4,2),F(1,2)];top=sorted(range(3),key=lambda i:-scores[i])[:2]
inverse=sorted(range(3),key=lambda i:-1/scores[i])[:2]
require(top==[1,0] and inverse==[2,0],'ratio direction')
def mv(A,x):return [sum(a*b for a,b in zip(row,x)) for row in A]
def transpose(A):return list(map(list,zip(*A)))
def mm(A,B):return [[sum(a*b for a,b in zip(row,col)) for col in zip(*B)] for row in A]
A=[[1,1],[0,1]];B=[[2,0],[0,1]];x=[1,2]
ordered=mv(B,mv(A,x));reordered=mv(A,mv(B,x));require(ordered==[6,2] and reordered==[4,2],'layer order retained')
record('layer_ratio_and_original_order',topk_importance_order=top,kept_network_order=sorted(top),inverse_ratio_changes_selection=inverse,
 original_order_output=ordered,reordered_output=reordered,zero_norm_policy='Not specified in the report; no division by zero is invented as valid.')

formula_calls=0
def silu(x):return x/(1+math.exp(-x))
def hidden(W1,W3,x):return [silu(a)*b for a,b in zip(mv(W1,x),mv(W3,x))]
def ffn(W1,W3,W2,x):
 global formula_calls
 formula_calls+=1;return mv(W2,hidden(W1,W3,x))
W1=[[1,2],[2,-1],[-1,3],[3,1]];W3=[[2,1],[1,2],[3,-1],[-2,1]];W2=[[1,2,3,4],[-2,3,1,-1]]
calibration=[[1,2],[-1,1],[2,-1],[1,1]]
importance=[sum(abs(hidden(W1,W3,x)[j]) for x in calibration)/len(calibration) for j in range(4)]
keep=sorted(range(4),key=lambda j:-importance[j])[:2];query=[1.5,-.5]
original=ffn(W1,W3,W2,query)
pruned=ffn([W1[j] for j in keep],[W3[j] for j in keep],[[row[j] for j in keep] for row in W2],query)
h=hidden(W1,W3,query);masked=mv(W2,[h[j] if j in keep else 0 for j in range(4)])
wrong=ffn([W1[j] for j in keep],[W3[j] for j in keep],[[row[j] for j in reversed(keep)] for row in W2],query)
require(max(abs(a-b) for a,b in zip(pruned,masked))<1e-12 and max(abs(a-b) for a,b in zip(pruned,wrong))>1e-3,'SwiGLU paired axes')
record('SwiGLU_pruning_axes',column_vector_convention=True,kept_hidden_indices=keep,original_output=original,pruned_output=pruned,
 masked_reference=masked,mismatched_W2_output=wrong,handwritten_formula_calls=formula_calls,not_original_model_code=True)

rotation=[[F(3,5),F(-4,5)],[F(4,5),F(3,5)]];rt=transpose(rotation);W=[[2,1],[3,-1]];x=[F(2),F(-1)]
require(mm(rt,rotation)==[[1,0],[0,1]],'orthogonal basis')
newW=mm(mm(rt,W),rotation);require(mv(rotation,mv(newW,mv(rt,x)))==mv(W,x),'full basis consistency')
u=[F(3,5),F(4,5)];v=[F(-4,5),F(3,5)];data=[[s*a for a in vec] for vec,scale in [(u,3),(v,1)] for s in [scale,-scale]]
energy=sum(sum(t*t for t in z) for z in data);lost=sum(sum((z[i]-u[i]*sum(a*b for a,b in zip(u,z)))**2 for i in range(2)) for z in data)
require(F(energy-lost,energy)==F(9,10),'known calibration subspace variance')
def rms(x,g):
 norm=math.sqrt(sum(float(t*t) for t in x)/len(x));return [float(a)*b/norm for a,b in zip(x,g)]
left=rms(mv(rt,x),[1,2]);right=mv(rt,rms(x,[1,2]))
require(max(abs(a-b) for a,b in zip(left,right))>1e-3,'learned diagonal RMSNorm does not commute')
record('shared_basis_and_norm_counterexample',retained_calibration_variance=0.9,full_linear_rotation_exact=True,
 learned_diagonal_norm_error=max(abs(a-b) for a,b in zip(left,right)),scope='Known two-dimensional subspace, not a fit of the paper model or an end-to-end pruning equivalence claim.')

def softmax(z):
 e=[math.exp(x-max(z)) for x in z];return [x/sum(e) for x in e]
def kl(p,z):return sum(a*math.log(a/b) for a,b in zip(p,softmax(z)))
gradient_cases=0
for teacher in [[.6,.3,.1],[.8,.1,.1],[.2,.3,.5]]:
 for z in [[0,0,0],[1,-1,2],[-2,.5,1]]:
  q=softmax(z)
  for j in range(3):
   plus=z[:];minus=z[:];plus[j]+=1e-5;minus[j]-=1e-5
   numeric=(kl(teacher,plus)-kl(teacher,minus))/(2e-5)
   require(abs(numeric-(q[j]-teacher[j]))<1e-8,'forward KL gradient');gradient_cases+=1
require(abs(kl([.6,.3,.1],[0,0,0])-kl([.8,.1,.1],[0,0,0]))>.01,'same argmax not same teacher')
record('forward_KL_logit_gradient',finite_difference_coordinates=gradient_cases,temperature=1,same_argmax_different_tail=True,training_steps=0)

soft_cases=0
def logistic(x):return 1/(1+math.exp(-x))
def softpair(delta,q,beta):
 s=logistic(beta*delta);return -q*math.log(s)-(1-q)*math.log(1-s)
for q,beta,delta in product([.2,.5,.7],[.1,.3,1.0],[-2.,0.,2.]):
 num=(softpair(delta+1e-5,q,beta)-softpair(delta-1e-5,q,beta))/(2e-5)
 require(abs(num-beta*(logistic(beta*delta)-q))<1e-8,'soft preference gradient');soft_cases+=1
opt=math.log(.7/.3)/.3;require(abs(logistic(.3*opt)-.7)<1e-12,'soft preference stationary point')
record('illustrative_soft_pair_loss',finite_difference_coordinates=soft_cases,soft_target_0_7_optimum_delta=opt,
 scope='Original two-sided logistic illustration; the report does not disclose its exact beta-rescaling implementation, which is not reproduced.')

samples=['correct']*3+['wrongA']*4+['wrongB']*9
mean=F(samples.count('correct'),len(samples));pass16=1-int('correct' not in samples);majority=max(set(samples),key=samples.count)=='correct'
pass5=1-F(math.comb(13,5),math.comb(16,5))
require(mean==F(3,16) and pass16==1 and not majority and pass5>mean,'evaluation protocols differ')
record('sample_mean_passk_majority',hypothetical_samples=16,correct_samples=3,single_sample_mean=float(mean),at_least_one_in_all16=pass16,
 pass5_without_replacement=float(pass5),majority_correct=majority,not_paper_predictions=True)

ratios=tables['tekken-ratio']['rows']['plotted-ratio'];savings=[1-1/r for r in ratios]
require(abs(savings[2]-.21875)<1e-12 and abs((1-1/1.3)-.3)>.05,'ratio denominator')
intervals=tables['large3-release-arena']['rows'];lo,err=intervals['Large3'];overlap={}
for name,(value,e) in intervals.items():overlap[name]=max(lo-err,value-e)<=min(lo+err,value+e)
require(overlap['Qwen3-2507-nonthinking'] and overlap['DeepSeek3.2-nonthinking'],'overlapping displayed intervals')
record('efficiency_and_uncertainty_denominators',conditional_Chinese_token_reduction=savings[2],conditional_30percent_ratio_reduction=1-1/1.3,
 condition='Only if chart compression ratio means old token count divided by new count; no tokenizer corpus or throughput was executed.',historical_displayed_interval_overlap=overlap)

require(len(checks)==13,'group count')
result={'passed':True,'groups':len(checks),'checks':checks,'selected_numeric_cells':452,'handwritten_SwiGLU_formula_calls':formula_calls,
 'full_model_forwards':0,'pretrained_weights':0,'training_steps':0,'GPU_calls':0,'upstream_code_execution':False,'new_dependencies':0,
 'limitations':['Finite arithmetic and source-field consistency only','No original evaluation harness or benchmark reproduced','No original tokenizer, pruning training, FP8 kernel, attention backend or distributed runtime executed'],
 'source_file':ident(Path(__file__)),'selected_cells_file':ident(D/'selected-cells.json')}
with (D/'finite-checks-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'selected_numeric_cells':452,'handwritten_SwiGLU_formula_calls':formula_calls,'full_model_forwards':0}))
