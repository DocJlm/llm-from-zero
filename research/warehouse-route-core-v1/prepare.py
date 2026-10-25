from pathlib import Path
import hashlib,inspect,json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';C=R/'.references/warehouse-route-core-v1'
sys.path.insert(0,str(L))
from route_io import read_jsonl,write_json
from neural_model import ARCH,VOCAB,encode_task,RouteNet
C.mkdir(exist_ok=False)
from torch.nn.modules import transformer
from torch import random as torch_random
files=[]
for module,name in [(transformer,'transformer.py'),(torch_random,'random.py')]:
    p=Path(inspect.getfile(module));raw=p.read_bytes();(C/name).write_bytes(raw)
    files.append({'path':(C/name).relative_to(R).as_posix(),'installed_source':str(p),'sha256':hashlib.sha256(raw).hexdigest(),
                  'version':str(torch.__version__),'reading_status':'cached_not_full_read'})
write_json(D/'api-source-cache.json',{'files':files,'context7':['/pytorch/pytorch/v2.9.1 notes/serialization.rst and notes/modules.rst returned excerpts',
    'Mask-focused Context7 search returned an unrelated functorch example; not adopted.'],'new_full_reading_credit':0})
base={'mode':'sft','seed':17,'profile':'diagnostic','total_steps':12,'batch_size':4,'microbatch':1,'actor_lr':.0003,'critic_lr':.0002,
      'lr_warmup':2,'value_warmup_steps':2,'epochs_per_rollout':2,'reward':'exact','policy_lambda':'fixed095','reduction':'token',
      'clip_low':.2,'clip_high':.2,'value_weight':.5,'entropy_weight':.01,'positive_nll_weight':0.,'eval_every':1,'grad_clip':1.,'weight_decay':.01}
for name,updates in [('diagnostic-sft',{}),('diagnostic-ppo-exact',{'mode':'ppo','actor_lr':.0001}),
                     ('diagnostic-ppo-flawed',{'mode':'ppo','actor_lr':.0001,'reward':'flawed'})]:
    write_json(L/'configs'/f'{name}.json',dict(base,**updates))
configs=[]
for seed in [17,29,43]:
    full=dict(base,seed=seed,profile='full',total_steps=1000,batch_size=32,microbatch=2,lr_warmup=50,eval_every=50)
    name=f'full-sft-seed{seed}';write_json(L/'configs'/f'{name}.json',full);configs.append(name)
    for label,delta in [('baseline',{}),('flawed',{'reward':'flawed'}),('length-gae',{'policy_lambda':'length'}),
                        ('response-mean',{'reduction':'response'}),('clip-higher',{'clip_high':.5}),('positive-nll',{'positive_nll_weight':.1})]:
        name=f'full-ppo-{label}-seed{seed}';c=dict(full,mode='ppo',total_steps=500,actor_lr=.0001,value_warmup_steps=50,**delta)
        write_json(L/'configs'/f'{name}.json',c);configs.append(name)
stats={}
for profile in ['full','diagnostic']:
    stats[profile]={}
    for split in ['train','validation','test','length_ood','structure_ood']:
        tasks=read_jsonl(L/'data-v1'/profile/split/'inputs.jsonl');truth=read_jsonl(L/'data-v1'/profile/split/'truth.jsonl')
        lengths=[len(encode_task(t)) for t in tasks];actions=[len(x['reference_actions']) for x in truth]
        stats[profile][split]={'tasks':len(tasks),'max_source_tokens':max(lengths),'max_reference_actions':max(actions),'max_task_budget':max(t['max_actions'] for t in tasks)}
torch.manual_seed(17);actor=RouteNet();critic=RouteNet('critic')
write_json(D/'preregistration.json',{'architecture':ARCH,'vocabulary':list(VOCAB),'actor_parameters':sum(p.numel() for p in actor.parameters()),
 'critic_parameters':sum(p.numel() for p in critic.parameters()),'input_lengths':stats,'full_configs_not_executed':configs,
 'training_steps_at_registration':0,'action_support':'present nodes plus STOP only; no edge/pickup masks',
 'neural_termination':'STOP or task budget; an invalid proposed edge is scored after the whole answer',
 'analytic_execution_boundary':'existing environment may reject an invalid move immediately; expected strict success agrees, sampled costs need not',
 'value_initialization':'copy common SFT actor backbone, independent zero value head; not an upstream reward model',
 'PPO_step':'one actor+critic optimizer update; two updates reuse a frozen behavior rollout; 5-step split retains first epoch of third rollout',
 'algorithm_choices':'gamma1, unwhitened advantages, detached MC critic targets, no KL reference, no dynamic group filtering; controlled teaching variant, not VAPO reproduction'})
print(json.dumps({'actor_parameters':sum(p.numel() for p in actor.parameters()),'critic_parameters':sum(p.numel() for p in critic.parameters()),'inputs':stats,'full_configs':len(configs)}))
