"""Original data and analytic references. The independent scorer never imports this module."""
import collections
import hashlib
import random
from pathlib import Path
from counter_io import VERSION,OPS,TOKENS,validate_task,input_hash,family_hash,digest,token_ids,write_json,write_jsonl

HELD_OUT_PATTERN=('SWAP','SUM0','SWAP')
SPLITS={'train':2048,'validation':256,'test':256,'length_ood':128,'combination_ood':128}

def step(state,operation):
    a,b=state
    if operation=='ADD0_1':a+=1
    elif operation=='ADD0_3':a+=3
    elif operation=='ADD1_1':b+=1
    elif operation=='ADD1_3':b+=3
    elif operation=='SWAP':a,b=b,a
    elif operation=='SUM0':a+=b
    else:raise ValueError('unknown operation')
    return [a%10,b%10]

def reference(task):
    validate_task(task);state=task['initial'][:];states=[]
    for op in task['operations']:
        state=step(state,op);states.append(state[:])
    return {'id':task['id'],'input_hash':input_hash(task),'family_hash':family_hash(task),
            'states':states,'final':[state[0],state[1],(state[0]+3*state[1])%10]}

def answer_ids(truth):
    return token_ids(['ANSWER',*map(str,truth['final']),'EOS'])

def trace_ids(truth):
    names=['THINK']
    for a,b in truth['states']:names+=['STATE',str(a),str(b),'SEP']
    return token_ids(names+['ENDTHINK'])+answer_ids(truth)

def held_out(ops):
    return any(tuple(ops[i:i+3])==HELD_OUT_PATTERN for i in range(len(ops)-2))

def new_task(rng,lo,hi):
    task={'id':'pending','version':VERSION,'initial':[rng.randrange(10),rng.randrange(10)],
          'operations':[rng.choice(OPS) for _ in range(rng.randint(lo,hi))],'registers':['A','B']}
    task['id']='ctr-'+family_hash(task)[:20]
    return task

def generate(seed=17):
    rng=random.Random(seed);groups={k:[] for k in SPLITS};seen=set();attempts=collections.Counter()
    for pool in ['regular','length_ood','combination_ood']:
        for _ in range(200000):
            if pool=='regular' and all(len(groups[k])==SPLITS[k] for k in ['train','validation','test']):break
            if pool!='regular' and len(groups[pool])==SPLITS[pool]:break
            attempts[pool]+=1
            task=new_task(rng,16 if pool=='length_ood' else 4,24 if pool=='length_ood' else 12)
            if held_out(task['operations'])!=(pool=='combination_ood'):continue
            identity=family_hash(task)
            if identity in seen:continue
            if pool=='regular':
                bucket=int(identity[:8],16)%10;split='train' if bucket<8 else 'validation' if bucket==8 else 'test'
            else:split=pool
            if len(groups[split])>=SPLITS[split]:continue
            groups[split].append(task);seen.add(identity)
        else:raise RuntimeError('bounded data generation exhausted: '+pool)
    for values in groups.values():values.sort(key=lambda x:x['id'])
    assert len(seen)==sum(SPLITS.values()) and all(len(groups[k])==v for k,v in SPLITS.items())
    return groups,dict(attempts)

def interventions(used,seed=170158):
    rng=random.Random(seed);tasks=[];pairs=[];seen=set(used)
    kinds=['initial']*4+['operation']*4+['swap_pair']*4+['budget']*2+['rename']*2
    for i,kind in enumerate(kinds):
        for _ in range(20000):
            a=new_task(rng,4,12)
            if family_hash(a) not in seen and not held_out(a['operations']):break
        else:raise RuntimeError('intervention base exhausted')
        b={**a,'initial':a['initial'][:],'operations':a['operations'][:],'registers':a['registers'][:]}
        if kind=='initial':b['initial'][0]=(b['initial'][0]+1)%10
        elif kind=='operation':
            old=reference(a)['final']
            for op in OPS:
                b['operations'][0]=op
                if reference(b)['final']!=old:break
            else:raise AssertionError('no effective operator intervention')
        elif kind=='swap_pair':b['operations']+=['SWAP','SWAP']
        elif kind=='rename':b['registers']=['X','Y']
        fam_a,fam_b=family_hash(a),family_hash(b)
        if fam_b in seen:raise RuntimeError('intervention variant overlaps an existing family')
        a['id']=f'pair-{i:02d}-a';b['id']=f'pair-{i:02d}-b';tasks.extend([a,b]);seen.update([fam_a,fam_b])
        expected=kind in ('initial','operation');assert (reference(a)['final']!=reference(b)['final'])==expected
        pairs.append({'pair_id':f'pair-{i:02d}','kind':kind,'a':a['id'],'b':b['id'],'expected_final_change':expected,
                      'policy_a':{'mode':'S','thinking_budget':64,'max_new_tokens':128},
                      'policy_b':{'mode':'S','thinking_budget':16 if kind=='budget' else 64,'max_new_tokens':128}})
    return tasks,pairs

def build(out,seed=17):
    out=Path(out);out.mkdir(exist_ok=False)
    groups,attempts=generate(seed);stats={}
    for split,tasks in groups.items():
        truths=[reference(t) for t in tasks]
        write_jsonl(out/'full'/split/'inputs.jsonl',tasks);write_jsonl(out/'full'/split/'truth.jsonl',truths)
        n={'train':16,'validation':8,'test':8,'length_ood':4,'combination_ood':4}[split]
        write_jsonl(out/'diagnostic'/split/'inputs.jsonl',tasks[:n]);write_jsonl(out/'diagnostic'/split/'truth.jsonl',truths[:n])
        stats[split]={'count':len(tasks),'diagnostic_count':n,'lengths':dict(sorted(collections.Counter(len(t['operations']) for t in tasks).items())),
          'operations':dict(collections.Counter(op for t in tasks for op in t['operations'])),'initial_0':sorted({t['initial'][0] for t in tasks}),'initial_1':sorted({t['initial'][1] for t in tasks}),
          'input_sha256':hashlib.sha256((out/'full'/split/'inputs.jsonl').read_bytes()).hexdigest(),'truth_sha256':hashlib.sha256((out/'full'/split/'truth.jsonl').read_bytes()).hexdigest()}
    variants,pairs=interventions({family_hash(t) for rows in groups.values() for t in rows})
    write_jsonl(out/'interventions/inputs.jsonl',variants);write_jsonl(out/'interventions/truth.jsonl',[reference(t) for t in variants]);write_json(out/'interventions/pairs.json',pairs)
    write_json(out/'manifest.json',{'version':VERSION,'seed':seed,'full_total':2816,'diagnostic_subset_total':40,'intervention_pairs':16,'intervention_inputs':32,
       'structural_identity':'initial+ordered operation sequence; excludes id and variable aliases; not full program equivalence',
       'regular_hash_buckets':'SHA256 first8 hex modulo10:0..7 train,8 validation,9 test','held_out_triple':HELD_OUT_PATTERN,'attempts':attempts,'splits':stats,
       'vocabulary':list(TOKENS),'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'neural_model_calls':0})
    return stats
