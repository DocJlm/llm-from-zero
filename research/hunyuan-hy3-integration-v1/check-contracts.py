"""Execute bounded Apache-2.0 source functions; no framework training/service.
Pinned sources/licenses are identified in acquisition and per-symbol output.
Registry decorators removed; annotations postponed. Arithmetic bodies intact.
The rollout metrics callback is an explicit no-op, so metrics aren't validated.
"""
from __future__ import annotations
from pathlib import Path
import ast,copy,json,hashlib,types,collections,math,os,logging
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
import torch,numpy as np
from transformers import PreTrainedTokenizerFast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-integration-v1';OLD=R/'.references/hunyuan-hy3-code-v1'
torch.set_num_threads(2);torch.manual_seed(148);rows=[];source=[];grad_calls=0
def record(name,condition,**details):
 assert condition,name
 rows.append({'name':name,**details})
def close(name,a,b,**details):
 torch.testing.assert_close(a,b,atol=1e-8,rtol=1e-7);record(name,True,max_abs=float((a-b).detach().abs().max()),**details)
def extract(file,names,env):
 tree=ast.parse(file.read_text(encoding='utf8'));body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]
 for node in tree.body:
  if isinstance(node,ast.FunctionDef) and node.name in names:
   source.append({'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'symbol':node.name,'lines':[node.lineno,node.end_lineno]});node=copy.deepcopy(node);node.decorator_list=[];body.append(node)
 assert len(body)==len(names)+1
 exec(compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(file),'exec'),env)
 return env
env={'torch':torch,'np':np,'defaultdict':collections.defaultdict,'AlgoConfig':type('AlgoConfig',(),{})}
extract(C/'verl/verl/utils/torch_functional.py',['masked_sum','masked_mean'],env)
env['verl_F']=types.SimpleNamespace(masked_sum=env['masked_sum'],masked_mean=env['masked_mean'])
extract(C/'verl/verl/trainer/ppo/core_algos.py',['compute_grpo_outcome_advantage','agg_loss','compute_policy_loss_vanilla'],env)
env['SAFETY_BOUND']=20.;env['compute_is_metrics']=lambda **kwargs:{}
extract(C/'verl/verl/trainer/ppo/rollout_corr_helper.py',['_parse_rollout_is_threshold','compute_rollout_correction_weights'],env)
# Grouping is by prompt identity, deliberately interleaved; singleton semantics explicit.
group=np.array(['a','b','a','b','a','solo']);score=torch.tensor([1.,4.,3.,0.,5.,2.],dtype=torch.float64);lens=torch.tensor([1,2,3,4,5,6]);mask=(torch.arange(6)[None,:]<lens[:,None]).double();rewards=torch.zeros_like(mask)
rewards[torch.arange(6),lens-1]=score
for norm in [False,True]:
 actual,returns=env['compute_grpo_outcome_advantage'](rewards,mask,group,norm_adv_by_std_in_grpo=norm)
 expected=[]
 for i,g in enumerate(group):
  vals=[float(score[j]) for j in range(6) if group[j]==g];mu=sum(vals)/len(vals) if len(vals)>1 else 0.;sd=math.sqrt(sum((v-mu)**2 for v in vals)/(len(vals)-1)) if len(vals)>1 else 1.
  a=(float(score[i])-mu)/(sd+1e-6) if norm else float(score[i])-mu;expected.append([a if k<int(lens[i]) else 0. for k in range(6)])
 close('advantage/std='+str(norm),actual,torch.tensor(expected,dtype=torch.float64));record('advantage/return_alias/'+str(norm),actual.data_ptr()==returns.data_ptr())
# Global normalization must survive uneven per-sequence lengths and split microbatches.
loss=torch.randn(8,8,dtype=torch.float64,requires_grad=True);lengths=list(range(1,9));mask=(torch.arange(8)[None,:]<torch.tensor(lengths)[:,None]).double()
for mode in ['token-mean','seq-mean-token-mean','seq-mean-token-sum','seq-mean-token-sum-norm']:
 totals=torch.stack([loss[i,:n].sum() for i,n in enumerate(lengths)])
 reference=totals.sum()/sum(lengths) if mode=='token-mean' else (totals/torch.tensor(lengths,dtype=torch.float64)).mean() if mode=='seq-mean-token-mean' else totals.mean()/11 if mode=='seq-mean-token-sum-norm' else totals.mean()
 for dp in [1,2,4]:
  # Simulated data-parallel averaging only. No distributed process is started.
  actual=sum(env['agg_loss'](loss[i::dp],mask[i::dp],mode,dp_size=dp,batch_num_tokens=sum(lengths),global_batch_size=8,loss_scale_factor=11) for i in range(dp))/dp
  close(f'aggregation/{mode}/dp{dp}',actual,reference)
  ga=torch.autograd.grad(actual,loss,retain_graph=True)[0];gb=torch.autograd.grad(reference,loss,retain_graph=True)[0];grad_calls+=2
  close(f'aggregation-gradient/{mode}/dp{dp}',ga,gb)
zero=env['agg_loss'](torch.zeros(1,3),torch.zeros(1,3),'seq-mean-token-mean')
record('zero-denominator-is-nonfinite',not torch.isfinite(zero).item(),scope='Characterization: caller must reject zero valid sequences')
# IcePop zeroes outside both limits; a single upper limit clamps instead.
ratios=torch.tensor([[.25,.5,1.,4.,8.,2.]],dtype=torch.float64,requires_grad=True);m=torch.tensor([[1,1,1,1,1,0]],dtype=torch.float64)
for threshold,expected in [('0.5_4.0',[0,.5,1,4,0,0]),(4.,[.25,.5,1,4,4,0])]:
 weights,metrics=env['compute_rollout_correction_weights'](ratios.log(),m,rollout_is='token',rollout_is_threshold=threshold)
 close('rollout-correction/'+str(threshold),weights,torch.tensor([expected],dtype=torch.float64));record('rollout-correction-detached/'+str(threshold),not weights.requires_grad)
for bad in [True,'',0,-1,'2_1','0_2','word',[],None]:
 try:env['_parse_rollout_is_threshold'](bad)
 except (TypeError,ValueError):record('threshold-rejected/'+repr(bad),True)
 else:raise AssertionError(bad)
# Asymmetric PPO and negative-advantage dual clip, independently evaluated scalars.
class Config(dict):__getattr__=dict.__getitem__
cfg=Config(clip_ratio=.2,clip_ratio_low=.2,clip_ratio_high=.28,clip_ratio_c=10.,global_batch_info={})
rs=[.1,.7,1.05,1.4,2.,20.];logp=torch.tensor([rs,rs],dtype=torch.float64).log();old=torch.zeros_like(logp);adv=torch.tensor([[1.]*6,[-1.]*6],dtype=torch.float64);pmask=torch.ones_like(logp)
actual,metrics=env['compute_policy_loss_vanilla'](old,logp,adv,pmask,loss_agg_mode='seq-mean-token-mean',config=cfg)
vals=[]
for a in [1.,-1.]:
 vals.append(sum(min(-a*10,max(-a*r,-a*min(1.28,max(.8,r)))) if a<0 else max(-a*r,-a*min(1.28,max(.8,r))) for r in rs)/6)
close('ppo-asymmetric-dualclip',actual,torch.tensor(sum(vals)/2,dtype=torch.float64))
# Tool input adapter body is executed independently from vLLM imports.
class ValidationError(ValueError):
 def __init__(self,message,parameter=None):super().__init__(message);self.parameter=parameter
envtool={'json':json,'logger':logging.getLogger('hy3-contract'),'VLLMValidationError':ValidationError};extract(C/'vllm/vllm/renderers/chat_utils/chat_message.py',['_postprocess_messages'],envtool);post=envtool['_postprocess_messages']
for argument,expected in [('{"key":"D0"}',{'key':'D0'}),({'key':'D0'},{'key':'D0'}),('',{}),(None,{}),('null',{}),('[]',{}),('42',{}),('true',{}),('{bad',{}),([],{}),(7,{})]:
 msgs=[{'role':'assistant','tool_calls':[{'type':'function','id':'a','function':{'name':'lookup','arguments':copy.deepcopy(argument)}}]}];post(msgs)
 record('tool-normalize/'+repr(argument),msgs[0]['tool_calls'][0]['function']['arguments']==expected)
for item in ['bad',{'type':'custom','function':{}},{'type':'function','function':[]}]:
 try:post([{'role':'assistant','tool_calls':[item]}])
 except ValidationError:record('tool-invalid-entry/'+repr(item),True)
 else:raise AssertionError(item)
msgs=[{'role':'assistant','tool_calls':[]}];post(msgs);record('tool-empty-list-removed','tool_calls' not in msgs[0])
tools=[{'type':'function','function':{'name':'lookup','description':'Read a rule','parameters':{'type':'object','properties':{'key':{'type':'string'}}}}}]
order_results=[]
for variant in ['Hy3-preview','Hy3']:
 tok=PreTrainedTokenizerFast.from_pretrained(str(OLD/'hf'/variant),local_files_only=True)
 messages=[{'role':'user','content':'查D0和D1'},{'role':'assistant','content':'','tool_calls':[{'id':i,'type':'function','function':{'name':'lookup','arguments':json.dumps({'key':k})}} for i,k in [('a','D0'),('b','D1')]]}]
 messages += [{'role':'tool','name':'lookup','tool_call_id':'b','content':'VALUE_B'},{'role':'tool','name':'lookup','tool_call_id':'a','content':'VALUE_A'}];post(messages)
 rendered=tok.apply_chat_template(messages,tools=tools,tokenize=False,add_generation_prompt=True)
 record('tool-order/'+variant,rendered.index('VALUE_B')<rendered.index('VALUE_A'))
 changed=copy.deepcopy(messages);changed[-2]['tool_call_id']='a';changed[-1]['tool_call_id']='b'
 same_ids=tok.apply_chat_template(changed,tools=tools,tokenize=False,add_generation_prompt=True)
 record('tool-id-not-serialized/'+variant,rendered==same_ids)
 order_results.append({'variant':variant,'rendered_sha256':hashlib.sha256(rendered.encode()).hexdigest(),'tool_order':['b','a'],'swapping_ids_changes_render':False})
out={'passed':True,'checks':rows,'check_count':len(rows),'autograd_calls':grad_calls,'source_symbols':source,'tool_order_results':order_results,'runtime':{'torch':torch.__version__,'transformers':'4.57.3'},'optimizer_updates':0,'models_loaded':False,'distributed_framework_or_service_executed':False,'adapters':['Only adopted pure functions; source bodies unchanged, decorators removed/annotations postponed','Config dictionary and error class compatibility containers','compute_is_metrics replaced by no-op: IS weight arithmetic tested, metrics not checked','DP partition averaging simulated in one CPU process; not distributed Megatron','Tool postprocess plus actual local tokenizer; not HTTP endpoint or full request validator'],'batch_unit_source_conclusion':{'prompt_batch':128,'rollout_n':16,'configured_mini':128,'effective_trajectory_mini':2048,'ppo_epochs_default':1,'planned_actor_updates_per_rollout':1,'scope':'Fixed script and ray trainer/engine selected source; no training run'}}
with (D/'contracts-v2.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(rows),'autograd_calls':grad_calls,'optimizer_updates':0})
