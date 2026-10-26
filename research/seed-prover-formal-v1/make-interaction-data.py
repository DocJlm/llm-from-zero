"""Original UI inputs, independent Python evidence oracle, real fixed ledgers."""
from pathlib import Path
from copy import deepcopy
import json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/63-answer-verifiers/proof-search-v1';sys.path.insert(0,str(L))
from canonical import world_id
from contracts import (ATOMS,SYSTEM,ContractError,canonical_bytes,check_cache,check_proof,
                       empty_cache,evidence,replan,sha,verify)
from budget import DEFAULT_LIMITS,check_ledger
from search import STRATEGIES,run_search
from oracle import truth_reference

world={'system':SYSTEM,'facts':['A'],'rules':[
 {'id':'r0','if':['A'],'then':'B'},{'id':'r1','if':['B'],'then':'C'},
 {'id':'r2','if':['C'],'then':'D'},{'id':'r3','if':['C'],'then':'B'}]}
def fact(a):return {'source':'fact','atom':a}
def previous(i):return {'source':'step','index':i}
def lemma(i):return {'source':'lemma','id':f'L{i}'}
def step(rule,ref,conclusion):return {'rule':rule,'premises':[ref],'conclusion':conclusion}
def proof(steps):return {'steps':steps,'result':previous(len(steps)-1)}
direct=proof([step('r0',fact('A'),'B'),step('r1',previous(0),'C'),step('r2',previous(1),'D')])
entries=[{'id':'L0','target':'B','depends':[],'proof':proof([step('r0',fact('A'),'B')])},
         {'id':'L1','target':'C','depends':['L0'],'proof':proof([step('r1',lemma(0),'C')])}]
plan={'version':'plan-1','goals':['B','C']}
def case(ident,label,description,**changes):
    return {'id':ident,'label':label,'description':description,'target':'D','world':deepcopy(world),
            'kind':'proof','proof':deepcopy(direct),'entries':None,'plan':None,'nextPlan':None,**changes}
cases=[
 case('direct','完整三步链','从唯一事实A出发，依次检查三条规则，最后再核目标D。'),
 case('wrong-target','换成目标H','三步推导本身仍合法，但末尾得到D；新的目标已经是H。',target='H'),
 case('missing-premise','偷偷引用H','第二步引用一个没有给出的事实H。末尾写对字母也补不上前提。'),
 case('cache','重放两个已证引理','先从A重放L0和L1的真实证明，再把它们用于原目标。',entries=deepcopy(entries),plan=deepcopy(plan),proof=proof([step('r2',lemma(1),'D')])),
 case('cycle','两个引理互相担保','L0想先借L1，L1又借L0。没有从原事实开始的证明链。',entries=deepcopy(entries),plan=deepcopy(plan),proof=proof([step('r2',lemma(1),'D')])),
 case('changed-prefix','重规划改掉已证前缀','L0已证明B，新计划却把这一步换成H。旧证据不能跟着名字搬过去。',entries=deepcopy(entries[:1]),plan=deepcopy(plan),nextPlan={'version':'plan-2','goals':['H','C']}),
 case('countermodel','给H找一个反模型','令A/B/C/D为真，其余为假：检查全部条件成立，目标H却为假。',target='H',kind='countermodel',proof={'assignment':[a in 'ABCD' for a in ATOMS]})]
cases[2]['proof']['steps'][1]['premises']=[fact('H')]
cases[4]['entries'][0]['proof']=proof([step('r3',lemma(1),'B')]);cases[4]['entries'][0]['depends']=['L1']

def task_for(target):
    ident=world_id(world)
    return {'id':ident+':'+target,'world_id':ident,'split':'test','world':world,'target':target}

def inspect(c):
    t=task_for(c['target']);known=set(world['facts']);trace=[];lemmas={};cache=None;p=c['plan']
    def add(stage,code='ok',status='passed'):
        trace.append({'stage':stage,'code':code,'status':status,'known':sorted(known)})
    try:
        if c['entries'] is not None:
            cache=empty_cache(t,p)
            for i,entry in enumerate(c['entries']):
                cache['entries']=c['entries'][:i+1]
                try:lemmas=check_cache(t,cache,p)
                except ContractError as exc:add('cache-'+str(i),exc.code,'rejected');raise
                known.add(entry['target']);add('cache-'+str(i))
            if c['nextPlan'] is not None:
                try:cache=replan(t,cache,p,c['nextPlan']);p=c['nextPlan']
                except ContractError as exc:add('replan',exc.code,'rejected');raise
                add('replan')
        if c['kind']=='proof':
            for i,s in enumerate(c['proof']['steps']):
                partial={'steps':c['proof']['steps'][:i+1],'result':previous(i)}
                try:check_proof(world,s['conclusion'],partial,lemmas)
                except ContractError as exc:add('step-'+str(i),exc.code,'rejected');raise
                known.add(s['conclusion']);add('step-'+str(i))
        else:
            values=dict(zip(ATOMS,c['proof']['assignment']))
            assert all(values[x] for x in world['facts'])
            assert all(not all(values[x] for x in r['if']) or values[r['then']] for r in world['rules'])
            known={x for x,v in values.items() if v};add('assignment')
        verdict=verify(t,evidence(t,c['kind'],c['proof']),cache,p)
        add('final',verdict['code'],'passed' if verdict['accepted'] else 'rejected')
        return {'id':c['id'],'trace':trace,'verdict':verdict}
    except ContractError as exc:
        return {'id':c['id'],'trace':trace,'verdict':{'status':'invalid','accepted':False,'code':exc.code}}

proof_oracles=[inspect(c) for c in cases]
presets=[{'id':'standard','label':'默认预算','limits':dict(DEFAULT_LIMITS)},
 {'id':'one-candidate','label':'只允许1个候选','limits':dict(DEFAULT_LIMITS,candidates=1,proposal_calls=1)},
 {'id':'no-verifier','label':'没有验证预算','limits':dict(DEFAULT_LIMITS,verifier_calls=0)},
 {'id':'two-rules','label':'只检查2次规则','limits':dict(DEFAULT_LIMITS,rule_checks=2)},
 {'id':'256-chars','label':'只有256个字符额度','limits':dict(DEFAULT_LIMITS,toy_char_tokens=256)},
 {'id':'zero','label':'所有预算为0','limits':dict.fromkeys(DEFAULT_LIMITS,0)}]
runs=[];prefixes=[]
for target in ['D','H']:
    t=task_for(target);gold=truth_reference(world,target)
    for strategy in STRATEGIES:
        for preset in presets:
            result=run_search(t,strategy,preset['limits']);check_ledger(result['ledger'])
            if result['status']!='unknown':assert (result['status']=='proof')==gold['entailed']
            ident=f'{target}/{strategy}/{preset["id"]}'
            row={'id':ident,'target':target,'strategy':strategy,'preset':preset['id'],
                 'status':result['status'],'reason':result['reason'],'ledger':result['ledger']}
            runs.append(row)
            for cursor in range(len(result['ledger']['events'])+1):
                events=result['ledger']['events'][:cursor];spent=dict.fromkeys(DEFAULT_LIMITS,0);phases={}
                for event in events:
                    if not event['accepted']:continue
                    phase=phases.setdefault(event['phase'],dict.fromkeys(DEFAULT_LIMITS,0))
                    for key,value in event['delta'].items():spent[key]+=value;phase[key]+=value
                prefixes.append({'id':ident,'cursor':cursor,'spent':spent,'phases':phases,
                    'status':row['status'] if cursor==len(result['ledger']['events']) else 'pending'})
payload={'schema':'original-proof-ui-v1','world':world,'cases':cases,'presets':presets,'runs':runs,
 'scope':'Original finite Horn examples and actual fixed deterministic search records; no model/Lean run.'}
target=R/'docs/.vitepress/theme/data/proof-lab.json';target.parent.mkdir(parents=True,exist_ok=True)
with target.open('xb') as f:f.write(canonical_bytes(payload))
oracles={'proof_cases':proof_oracles,'budget_prefixes':prefixes,'counts':{'proof_cases':len(cases),
 'proof_states':sum(len(x['trace'])+1 for x in proof_oracles),'budget_runs':len(runs),'budget_prefixes':len(prefixes)},
 'lab_context_sha256':sha(world),'model_calls':0,'Lean_compilations':0}
with (D/'python-oracles.json').open('xb') as f:f.write(canonical_bytes(oracles))
print(json.dumps({'status':'generated',**oracles['counts'],'ui_data_bytes':target.stat().st_size}))
