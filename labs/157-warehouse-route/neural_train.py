"""CPU diagnostic SFT/PPO with full state and in-rollout epoch recovery."""
from pathlib import Path
import copy,hashlib,json,math,platform,random,sys
from collections import Counter
import torch
from neural_model import ARCH,VOCAB,RouteNet,tensors,generate,state_hash
from neural_objectives import advantages,ppo_terms,reduction_weights,selected_and_entropy
from neural_state import save_state,load_state,atomic_json,tree_hash
from neural_infer import load_model,infer
from route_io import content_hash,read_jsonl,unique_tasks
from finite_routes import exact_reward,flawed_reward
from independent_score import score

HERE=Path(__file__).resolve().parent
SOURCES=['neural_model.py','neural_objectives.py','neural_state.py','neural_infer.py','neural_train.py','neural_train_cli.py',
         'route_io.py','finite_routes.py','independent_score.py']


def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lr_at(step,total,warmup,peak):
    if step<warmup:return peak*(step+1)/max(1,warmup)
    return peak*.5*(1+math.cos(math.pi*(step-warmup)/max(1,total-warmup)))


class Sampler:
    def __init__(self,n,seed):self.n=n;self.rng=torch.Generator().manual_seed(seed);self.order=[];self.cursor=0;self.epoch=0
    def take(self,count):
        out=[]
        while len(out)<count:
            if self.cursor==len(self.order):self.order=torch.randperm(self.n,generator=self.rng).tolist();self.cursor=0;self.epoch+=1
            k=min(count-len(out),self.n-self.cursor);out+=self.order[self.cursor:self.cursor+k];self.cursor+=k
        return out
    def state(self):return {'order':self.order,'cursor':self.cursor,'epoch':self.epoch,'rng':self.rng.get_state()}
    def restore(self,s):
        if s['order']==[] and s['cursor']==0 and s['epoch']==0:
            self.rng.set_state(s['rng']);return
        if sorted(s['order'])!=list(range(self.n)) or not 0<=s['cursor']<=self.n or s['epoch']<1:raise ValueError('sampler state')
        self.order=s['order'];self.cursor=s['cursor'];self.epoch=s['epoch'];self.rng.set_state(s['rng'])


def dataset(root,split):
    tasks=read_jsonl(root/split/'inputs.jsonl');truth=read_jsonl(root/split/'truth.jsonl');unique_tasks(tasks)
    by={x['id']:x for x in truth}
    if len(by)!=len(truth) or set(by)!={t['id'] for t in tasks}:raise ValueError('target identity')
    for t in tasks:
        if by[t['id']]['input_hash']!=content_hash(t) or exact_reward(t,by[t['id']]['reference_actions'])!=1:raise ValueError('supervised reference')
    return tasks,[by[t['id']]['reference_actions'] for t in tasks]


def validate_config(c):
    expected={'mode','seed','profile','total_steps','batch_size','microbatch','actor_lr','critic_lr','lr_warmup',
              'value_warmup_steps','epochs_per_rollout','reward','policy_lambda','reduction','clip_low','clip_high',
              'value_weight','entropy_weight','positive_nll_weight','eval_every','grad_clip','weight_decay'}
    if set(c)!=expected or c['mode'] not in ('sft','ppo') or c['profile'] not in ('diagnostic','full'):raise ValueError('configuration schema')
    for key in ['seed','total_steps','batch_size','microbatch','lr_warmup','value_warmup_steps','epochs_per_rollout','eval_every']:
        if type(c[key]) is not int or c[key]<(0 if key in ('seed','lr_warmup','value_warmup_steps') else 1):raise ValueError(key)
    if c['batch_size']%c['microbatch'] or c['reward'] not in ('exact','flawed') or c['policy_lambda'] not in ('fixed095','length') or c['reduction'] not in ('token','response'):raise ValueError('configuration choice')
    for k in ['actor_lr','critic_lr','value_weight','entropy_weight','positive_nll_weight','grad_clip','weight_decay','clip_low','clip_high']:
        if type(c[k]) not in (int,float) or not math.isfinite(c[k]) or c[k]<0:raise ValueError(k)
    if not 0<=c['clip_low']<1 or c['actor_lr']<=0 or c['critic_lr']<=0 or c['grad_clip']<=0:raise ValueError('configuration bounds')


@torch.no_grad()
def evaluate(actor,tasks,targets):
    numerator=0.;denominator=0
    for t,a in zip(tasks,targets):
        src,prefix,labels=tensors([t],[a]);chosen,_,valid=selected_and_entropy(actor(src,prefix),[t],labels)
        numerator+=float(-chosen[valid].sum());denominator+=int(valid.sum())
    responses=infer(actor,tasks);graded=score(tasks,responses)
    return {'loss':numerator/denominator,'tokens':denominator,'successes':graded['successes'],
            'denominator':graded['denominator'],'responses':responses,'reasons':graded['reasons']}


def sample_rollout(actor,critic,tasks,rng,config,version):
    policy_hash=state_hash(actor.state_dict());rows=[]
    for task in tasks:
        generated=generate(actor,task,rng=rng)
        src,prefix,labels=tensors([task],[generated['actions']])
        with torch.no_grad():
            values=critic(src,prefix)[0].tolist()
            actual_lp,_,valid=selected_and_entropy(actor(src,prefix),[task],labels)
        # Generation with cached encoder and a full causal pass must agree.
        error=max(abs(x-y) for x,y in zip(generated['logprobs'],actual_lp[0].tolist()))
        if error>3e-5:raise ValueError('behavior logprob replay mismatch')
        reward=(exact_reward if config['reward']=='exact' else flawed_reward)(task,generated['actions'])
        lam=.95 if config['policy_lambda']=='fixed095' else 1-1/len(values)
        adv,returns=advantages(reward,values,lam)
        rows.append({'task':task,'actions':generated['actions'],'old_logprobs':generated['logprobs'],'old_values':values,
                     'advantages':adv,'returns':returns,'reward':reward,'strict_success':exact_reward(task,generated['actions']),
                     'termination':generated['termination'],'policy_lambda':lam,'behavior_version':version,'behavior_hash':policy_hash,
                     'replay_max_error':error})
    return {'rows':rows,'epochs_done':0,'behavior_version':version,'behavior_hash':policy_hash}


def update_actor_critic(actor,critic,actor_opt,critic_opt,rollout,config,value_only=False):
    rows=rollout['rows'];lengths=[len(r['actions']) for r in rows];weights=reduction_weights(lengths,config['reduction'])
    positives=sum(n for n,r in zip(lengths,rows) if r['reward']==1)
    actor_opt.zero_grad(set_to_none=True);critic_opt.zero_grad(set_to_none=True)
    sums=Counter();backward=0
    for start in range(0,len(rows),config['microbatch']):
        group=rows[start:start+config['microbatch']];tasks=[r['task'] for r in group];acts=[r['actions'] for r in group]
        src,prefix,labels=tensors(tasks,acts);valid=labels.ne(-100)
        target=torch.zeros_like(labels,dtype=torch.float32);old=torch.zeros_like(target);adv=torch.zeros_like(target)
        ws=torch.tensor(weights[start:start+len(group)])[:,None]
        positive_mask=torch.tensor([r['reward']==1 for r in group])[:,None]&valid
        for i,r in enumerate(group):
            n=len(r['actions']);target[i,:n]=torch.tensor(r['returns']);old[i,:n]=torch.tensor(r['old_logprobs']);adv[i,:n]=torch.tensor(r['advantages'])
        values=critic(src,prefix)
        # Critic is independently parameterized; MC target is detached.
        value_loss=.5*((values-target).square()*valid*ws).sum()
        scale=1. if value_only else config['value_weight'];(scale*value_loss).backward();backward+=1
        sums['value_loss']+=float(value_loss.detach())
        if not value_only:
            terms,chosen,entropy,ratio=ppo_terms(actor(src,prefix),tasks,labels,old,adv,config['clip_low'],config['clip_high'])
            policy=(terms*ws).sum();ent=(entropy*ws).sum()
            nll=-chosen[positive_mask].sum()/positives if positives else chosen.sum()*0.
            loss=policy-config['entropy_weight']*ent+config['positive_nll_weight']*nll
            loss.backward();backward+=1
            sums['policy_loss']+=float(policy.detach());sums['entropy']+=float(ent.detach());sums['positive_nll']+=float(nll.detach())
            sums['clipped_tokens']+=int(((ratio<1-config['clip_low'])|(ratio>1+config['clip_high']))[valid].sum())
    vnorm=torch.nn.utils.clip_grad_norm_(critic.parameters(),config['grad_clip'],error_if_nonfinite=True);critic_opt.step()
    if not value_only:
        anorm=torch.nn.utils.clip_grad_norm_(actor.parameters(),config['grad_clip'],error_if_nonfinite=True);actor_opt.step();sums['actor_grad_norm']=float(anorm)
    sums['critic_grad_norm']=float(vnorm);sums['backward_calls']=backward;sums['tokens']=sum(lengths);sums['positive_tokens']=positives
    return dict(sums)


def train(config,out,until,resume=False,initial=None):
    validate_config(config);out=Path(out);root=HERE/'data-v1'/config['profile']
    if type(until) is not int or not 0<=until<=config['total_steps']:raise ValueError('stop cursor outside total budget')
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    runtime={'python':sys.version,'torch':str(torch.__version__),'platform':platform.system(),'threads':2,'device':'cpu','precision':'float32'}
    train_tasks,train_targets=dataset(root,'train');val_tasks,val_targets=dataset(root,'validation')
    contract={'config':config,'runtime':runtime,'architecture':ARCH,'vocabulary':list(VOCAB),
              'sources':{s:file_hash(HERE/s) for s in SOURCES},
              'data':{f'{s}/{n}.jsonl':file_hash(root/s/(n+'.jsonl')) for s in ['train','validation'] for n in ['inputs','truth']},
              'initializer_sha256':file_hash(initial) if initial else None}
    if (config['mode']=='ppo')!=(initial is not None):raise ValueError('PPO requires the common SFT initializer; SFT requires no initializer')
    if resume:
        state=load_state(out/'checkpoint.pt')
        if state.get('format')!='warehouse-checkpoint-v1' or state['contract']!=contract:raise ValueError('checkpoint source/data/config/runtime/initializer mismatch')
        if not 0<=state['step']<=until or len(state['history'])!=state['step']:raise ValueError('checkpoint cursor/history')
        if [x['step'] for x in state['history']]!=list(range(1,state['step']+1)):raise ValueError('history sequence')
        if state['scheduler']!={'next_step':state['step'],'total_steps':config['total_steps'],'warmup':config['lr_warmup']}:raise ValueError('scheduler state')
        pending=state['pending']
        if pending and (not 0<pending['epochs_done']<config['epochs_per_rollout'] or pending['behavior_version']+pending['epochs_done']!=state['step']):raise ValueError('pending rollout cursor')
        if config['mode']=='ppo' and bool(pending)!=(state['step']%config['epochs_per_rollout']!=0):raise ValueError('missing or extra pending rollout')
    else:
        if out.exists():raise ValueError('output already exists; use resume')
        out.mkdir(parents=True);atomic_json(out/'contract.json',contract);state=None
    random.seed(config['seed']);torch.manual_seed(config['seed'])
    actor=RouteNet();critic=RouteNet('critic') if config['mode']=='ppo' else None
    if initial:
        init_actor,_=load_model(initial);actor.load_state_dict(init_actor.state_dict())
        critic.load_state_dict({k:v for k,v in actor.state_dict().items() if not k.startswith('head.')},strict=False)
        with torch.no_grad():critic.head.weight.zero_();critic.head.bias.zero_()
    actor_opt=torch.optim.AdamW(actor.parameters(),lr=config['actor_lr'],weight_decay=config['weight_decay'])
    critic_opt=torch.optim.AdamW(critic.parameters(),lr=config['critic_lr'],weight_decay=config['weight_decay']) if critic else None
    sampler=Sampler(len(train_tasks),config['seed']+101);sample_rng=torch.Generator().manual_seed(config['seed']+202)
    history=[];rollouts=[];warmup=[];pending=None;step=0;validations=[];best_state=None;best_metric=None;best_step=0
    initial_hash=state_hash(actor.state_dict());cost=Counter()
    if state:
        actor.load_state_dict(state['actor']);actor_opt.load_state_dict(state['actor_optimizer']);actor.calls.update(state['actor_calls'])
        if critic:
            critic.load_state_dict(state['critic']);critic_opt.load_state_dict(state['critic_optimizer']);critic.calls.update(state['critic_calls'])
        random.setstate(state['python_rng']);torch.set_rng_state(state['torch_rng']);sample_rng.set_state(state['sample_rng']);sampler.restore(state['sampler'])
        history=state['history'];rollouts=state['rollouts'];warmup=state['warmup'];pending=state['pending'];step=state['step']
        validations=state['validations'];best_state=state['best_state'];best_metric=state['best_metric'];best_step=state['best_step'];cost.update(state['cost'])
        initial_hash=state['initial_actor_hash']

    def validation():
        nonlocal best_state,best_metric,best_step
        result=evaluate(actor,val_tasks,val_targets);result['step']=step;validations.append(result)
        metric=(result['successes']/result['denominator'],-result['loss'])
        if best_metric is None or metric>tuple(best_metric):best_metric=list(metric);best_state=copy.deepcopy(actor.state_dict());best_step=step

    def checkpoint():
        payload={'format':'warehouse-checkpoint-v1','contract':contract,'step':step,'actor':actor.state_dict(),
           'critic':critic.state_dict() if critic else None,'actor_optimizer':actor_opt.state_dict(),'critic_optimizer':critic_opt.state_dict() if critic else None,
           'scheduler':{'next_step':step,'total_steps':config['total_steps'],'warmup':config['lr_warmup']},
           'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'sample_rng':sample_rng.get_state(),'sampler':sampler.state(),
           'history':history,'warmup':warmup,'pending':pending,'rollouts':rollouts,'validations':validations,
           'best_state':best_state,'best_metric':best_metric,'best_step':best_step,'initial_actor_hash':initial_hash,
           'actor_calls':dict(actor.calls),'critic_calls':dict(critic.calls) if critic else {},'cost':dict(cost)}
        save_state(out/'checkpoint.pt',payload)
        save_state(out/'model.pt',{'format':'warehouse-model-v1','architecture':ARCH,'vocabulary':list(VOCAB),'model':best_state,
                   'model_hash':state_hash(best_state),'selection':{'step':best_step,'validation_success_rate':best_metric[0],'validation_loss':-best_metric[1]},
                   'training_contract_hash':tree_hash(contract),'parameters':sum(p.numel() for p in actor.parameters())})
        atomic_json(out/'history.json',{'updates':history,'warmup':warmup,'validations':validations,'cost':dict(cost),
          'actor_calls':dict(actor.calls),'critic_calls':dict(critic.calls) if critic else {},'parameters':{'actor':sum(p.numel() for p in actor.parameters()),
          'critic':sum(p.numel() for p in critic.parameters()) if critic else 0},'initial_actor_hash':initial_hash,'best_step':best_step,
          'pending_epochs_done':pending['epochs_done'] if pending else None})

    if not state:validation()
    if critic and not state:
        for w in range(config['value_warmup_steps']):
            ids=sampler.take(config['batch_size']);batch=[train_tasks[i] for i in ids]
            batch_rollout=sample_rollout(actor,critic,batch,sample_rng,config,0)
            before=state_hash(actor.state_dict());stats=update_actor_critic(actor,critic,actor_opt,critic_opt,batch_rollout,config,value_only=True)
            assert state_hash(actor.state_dict())==before
            warmup.append({'index':w+1,'rollout':batch_rollout,'metrics':stats})
            cost['critic_updates']+=1;cost['backward_calls']+=stats['backward_calls'];cost['sampled_trajectories']+=len(batch);cost['generated_tokens']+=sum(len(r['actions']) for r in batch_rollout['rows'])
    while step<until:
        actor_opt.param_groups[0]['lr']=lr_at(step,config['total_steps'],config['lr_warmup'],config['actor_lr'])
        if critic_opt:critic_opt.param_groups[0]['lr']=lr_at(step,config['total_steps'],config['lr_warmup'],config['critic_lr'])
        if config['mode']=='sft':
            ids=sampler.take(config['batch_size']);lengths=[len(train_targets[i]) for i in ids];actor_opt.zero_grad(set_to_none=True);loss_value=0.
            for offset in range(0,len(ids),config['microbatch']):
                part=ids[offset:offset+config['microbatch']];tasks=[train_tasks[i] for i in part];actions=[train_targets[i] for i in part]
                src,prefix,labels=tensors(tasks,actions);chosen,_,valid=selected_and_entropy(actor(src,prefix),tasks,labels)
                loss=-chosen[valid].sum()/sum(lengths);loss.backward();loss_value+=float(loss.detach());cost['backward_calls']+=1
            norm=torch.nn.utils.clip_grad_norm_(actor.parameters(),config['grad_clip'],error_if_nonfinite=True);actor_opt.step();cost['actor_updates']+=1
            metrics={'loss':loss_value,'tokens':sum(lengths),'grad_norm':float(norm),'sample_ids':[train_tasks[i]['id'] for i in ids]}
        else:
            if pending is None:
                ids=sampler.take(config['batch_size']);pending=sample_rollout(actor,critic,[train_tasks[i] for i in ids],sample_rng,config,step)
                rollouts.append(copy.deepcopy(pending));cost['sampled_trajectories']+=len(ids);cost['generated_tokens']+=sum(len(r['actions']) for r in pending['rows'])
            metrics=update_actor_critic(actor,critic,actor_opt,critic_opt,pending,config)
            cost['actor_updates']+=1;cost['critic_updates']+=1;cost['backward_calls']+=metrics['backward_calls']
            metrics.update(reward_mean=sum(r['reward'] for r in pending['rows'])/len(pending['rows']),
                           strict_successes=sum(r['strict_success'] for r in pending['rows']),denominator=len(pending['rows']),
                           behavior_version=pending['behavior_version'],epoch_in_rollout=pending['epochs_done']+1)
            pending['epochs_done']+=1
            if pending['epochs_done']==config['epochs_per_rollout']:pending=None
        step+=1;history.append({'step':step,'actor_lr':actor_opt.param_groups[0]['lr'],'metrics':metrics})
        if step%config['eval_every']==0 or step==config['total_steps']:validation()
        checkpoint()
    if (until==0 and not state) or (state and state['step']==until):checkpoint()
    return {'step':step,'best_step':best_step,'cost':dict(cost),'actor_hash':state_hash(actor.state_dict())}
