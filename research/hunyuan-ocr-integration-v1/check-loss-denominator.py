from pathlib import Path
import ast,copy,hashlib,json,types
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-integration-v1/verl/verl/trainer/ppo'
torch.set_num_threads(1);sources=[];checks=[]
def take(path,names,env):
    body=[]
    for n in ast.parse(path.read_text(encoding='utf8')).body:
        if isinstance(n,ast.FunctionDef) and n.name in names:
            x=copy.deepcopy(n);x.decorator_list=[];body.append(x);sources.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'node':n.name,'lines':[n.lineno,n.end_lineno]})
    assert len(body)==len(names)
    m=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+body,type_ignores=[])
    exec(compile(ast.fix_missing_locations(m),str(path),'exec'),env)
def masked_sum(x,m,axis=None):return (x*m).sum(dim=axis)
def masked_mean(x,m,axis=None):return (x*m).sum(dim=axis)/m.sum(dim=axis)
env={'torch':torch,'SAFETY_BOUND':20.,'verl_F':types.SimpleNamespace(masked_sum=masked_sum,masked_mean=masked_mean),'compute_is_metrics':lambda **kw:{},'AlgoConfig':type('UnusedAlgoConfig',(),{})}
take(C/'rollout_corr_helper.py',['_parse_rollout_is_threshold','compute_rollout_correction_weights'],env)
take(C/'core_algos.py',['agg_loss','compute_policy_loss_vanilla'],env)
def check(name,ok,**detail):assert bool(ok),(name,detail);checks.append({'name':name,**detail})
for spec in [True,'','5_0.2',0]:
    try:env['_parse_rollout_is_threshold'](spec)
    except (ValueError,TypeError):check('invalid_threshold_'+str(spec),True)
    else:raise AssertionError(spec)
check('upper_lower_order',env['_parse_rollout_is_threshold']('0.2_5.0')==(5.,.2))
ratios=torch.tensor([[.1,.25,1.,4.,10.]],dtype=torch.float64);log_ratio=ratios.log().requires_grad_();mask=torch.tensor([[1.,1.,1.,1.,0.]],dtype=torch.float64)
w,metrics=env['compute_rollout_correction_weights'](log_ratio,mask,rollout_is='token',rollout_is_threshold='0.2_5.0',rollout_is_batch_normalize=False)
check('icepop_zero_outside_and_detach',torch.allclose(w,torch.tensor([[0,.25,1,4,0]],dtype=torch.float64)) and not w.requires_grad,weights=w.tolist(),oob_fraction=metrics['rollout_is_oob_ratio'])
check('original_response_mask_unchanged',mask.tolist()==[[1,1,1,1,0]])
class Config(types.SimpleNamespace):
    def get(self,k,default=None):return getattr(self,k,default)
cfg=Config(clip_ratio=.2,clip_ratio_low=.2,clip_ratio_high=.28,clip_ratio_c=1.5,global_batch_info={})
old=torch.zeros_like(mask);new=torch.zeros_like(mask,requires_grad=True);a=torch.tensor([[1,2,3,4,5]],dtype=torch.float64)
loss,_=env['compute_policy_loss_vanilla'](old,new,a,mask,config=cfg,rollout_is_weights=w)
expected=-(2*.25+3*1+4*4)/4
check('token_mean_keeps_zero_IS_tokens_in_denominator',abs(float(loss.detach())-expected)<1e-12,source_loss=float(loss.detach()),valid_token_count=4,kept_token_count=3,paper_retained_token_mean=-(2*.25+3+16)/3)
grad=torch.autograd.grad(loss,new)[0];check('policy_gradient_matches_explicit_denominator',torch.allclose(grad,torch.tensor([[0,-.125,-.75,-4,0]],dtype=torch.float64)))
zero,_=env['compute_rollout_correction_weights'](torch.log(torch.full_like(mask,.01)),mask,rollout_is_threshold='0.2_5.0')
loss_zero,_=env['compute_policy_loss_vanilla'](old,old,a,mask,config=cfg,rollout_is_weights=zero)
check('all_filtered_returns_zero_PG_not_a_skip_event',loss_zero==0,full_optimizer_or_KL_skip_not_verified=True)
# Explicit global token accounting for two microbatches, a single-process algebraic check.
values=torch.tensor([[1.,3.,9.],[2.,8.,4.]]);m=torch.tensor([[1.,1.,0.],[1.,0.,0.]])
global_loss=env['agg_loss'](values,m,'token-mean');parts=[env['agg_loss'](values[i:i+1],m[i:i+1],'token-mean',dp_size=2,batch_num_tokens=3) for i in range(2)]
check('global_denominator_DP_algebra',torch.allclose(sum(parts)/2,global_loss) and abs(float(global_loss)-2)<1e-6,real_distributed_run=False)
try:env['agg_loss'](values,m,'token-mean',dp_size=2)
except ValueError:check('DP_requires_global_count',True)
else:raise AssertionError('missing global tokens')
result={'passed':True,'checks':checks,'checks_count':len(checks),'sources':sources,'fork_revision':'24a15dab4813ce4962b43144b20da2a0a54254f5','adaptations':['Selected source methods only, decorators removed, annotations postponed','Metrics-only compute_is_metrics stubbed; masked sum/mean supplied as elementary tensor reductions','Transparent config carrier and unused AlgoConfig type; no full trainer/Ray/FSDP'],'scope':'Published helper and PPO aggregation algebra; full training does not run. Paper kept-token denominator and current helper/vanilla composition differ.','accounting':{'autograd_calls':1,'neural_calls':0,'optimizer_updates':0,'real_GPU_or_DDP':False}}
with (D/'loss-denominator-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(checks),'loss':float(loss.detach()),'autograd_calls':1,'model_calls':0})
