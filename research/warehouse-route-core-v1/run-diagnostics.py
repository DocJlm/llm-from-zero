from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route'
sys.path.insert(0,str(L))
from neural_state import load_state,tree_hash
from neural_model import state_hash
from route_io import write_json
version=sys.argv[1] if len(sys.argv)>1 else 'v1';assert version in ('v1','v2','v3')
suffix='-'+version if version!='v1' else ''
runs=L/'runs'/('core-'+version);steps=[];comparisons=[]
def run(label,mode,branch,until,resume=False,initial=None):
    label+=suffix
    out=runs/(mode+'-'+branch);cmd=[sys.executable,'-B','-X','utf8',str(L/'neural_train_cli.py'),'--config',str(L/'configs'/('diagnostic-'+mode+'.json')),
        '--out',str(out),'--until',str(until)]
    if resume:cmd+=['--resume']
    if initial:cmd+=['--initial',str(initial)]
    log=D/(label+'.log');status=D/(label+'.status.json');assert not log.exists() and not status.exists()
    started=time.time()
    with log.open('xb') as f:
        p=subprocess.Popen(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT)
        write_json(D/(label+'.started.json'),{'pid':p.pid,'command':cmd,'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        code=p.wait()
    item={'command':cmd,'exit_code':code,'seconds':time.time()-started,'log':log.name};write_json(status,item);steps.append(item)
    print(label,code,round(item['seconds'],3),flush=True)
    if code:raise RuntimeError(label)
    state=load_state(out/'checkpoint.pt')
    if until==5:
        write_json(D/(label+'-cursor.json'),{'step':state['step'],'state_tree_hash':tree_hash(state),'sampler_cursor':state['sampler']['cursor'],
                   'pending_epochs_done':state['pending']['epochs_done'] if state['pending'] else None,
                   'pending_behavior_version':state['pending']['behavior_version'] if state['pending'] else None,
                   'scheduler':state['scheduler'],'rollout_groups':len(state['rollouts'])})
    return out

def compare(mode):
    a=load_state(runs/(mode+'-continuous')/'checkpoint.pt');b=load_state(runs/(mode+'-split')/'checkpoint.pt');leaves=0
    def walk(x,y,path='root'):
        nonlocal leaves
        if isinstance(x,torch.Tensor):
            assert isinstance(y,torch.Tensor) and x.dtype==y.dtype and x.shape==y.shape and torch.equal(x,y),path;leaves+=1
        elif isinstance(x,dict):
            assert isinstance(y,dict) and set(x)==set(y),path
            for k in x:walk(x[k],y[k],path+'.'+str(k))
        elif isinstance(x,(list,tuple)):
            assert type(x)==type(y) and len(x)==len(y),path
            for i,(v,w) in enumerate(zip(x,y)):walk(v,w,path+f'[{i}]')
        else:assert type(x)==type(y) and x==y,(path,x,y)
    walk(a,b);assert tree_hash(a)==tree_hash(b)
    if mode!='sft':
        mid=json.loads((D/(mode+'-first5'+suffix+'-cursor.json')).read_text(encoding='utf8'))
        assert mid['pending_epochs_done']==1 and mid['pending_behavior_version']==4
    result={'mode':mode,'all_state_exact':True,'tensor_leaves':leaves,'tree_hash':tree_hash(a),'actor_hash':state_hash(a['actor']),
       'cost_per_run':a['cost'],'actor_calls_per_run':a['actor_calls'],'critic_calls_per_run':a['critic_calls'],
       'validation_best_step':a['best_step'],'validation_best_metric':a['best_metric'],'initial_actor_hash':a['initial_actor_hash'],
       'total_steps':a['step'],'warmup_steps':len(a['warmup']),'rollout_groups':len(a['rollouts'])}
    comparisons.append(result);print('exact full-state match',mode,leaves,flush=True)

sft=run('sft-continuous','sft','continuous',12)
run('sft-first5','sft','split',5);run('sft-resume7','sft','split',12,True);compare('sft')
for mode in ['ppo-exact','ppo-flawed']:
    run(mode+'-continuous',mode,'continuous',12,initial=sft/'model.pt')
    run(mode+'-first5',mode,'split',5,initial=sft/'model.pt')
    run(mode+'-resume7',mode,'split',12,True,sft/'model.pt');compare(mode)
common=load_state(sft/'model.pt')['model_hash']
assert all(c['initial_actor_hash']==common for c in comparisons[1:])
write_json(D/('diagnostic-comparison'+suffix+'.json'),{'comparisons':comparisons,'common_SFT_initializer_hash':common,'process_runs':steps,
          'scope':'same-runtime CPU full-state equivalence; 3 modes each continuous12 vs new-process5+7; not capability or multi-seed validation'})
