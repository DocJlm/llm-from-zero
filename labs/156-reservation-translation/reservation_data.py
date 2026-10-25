"""Deterministic original data construction, kept outside inference and scoring imports."""
from pathlib import Path
from collections import Counter
import hashlib,itertools,json,random
from reservation_render import render,object_text,CONTEXT

VERSION='reservation-2'
ACTORS=['member','guest','staff'];ACTIONS=['reserve','renew','confirm','cancel']
VALIDATION={('member','cancel',False),('guest','renew',True),('staff','reserve',False)}
TEST={('member','confirm',False),('guest','cancel',True),('staff','renew',False)}
SIZES={'full':{'train':4096,'validation':512,'test':512,'ood':512},'diagnostic':{'train':16,'validation':8,'test':8,'ood':8}}

def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(x):return hashlib.sha256(x).hexdigest()
def family(ast):return {k:ast[k] for k in ['actor','action','allowed','object','condition']}
def group(ast):return sha(canonical(family(ast)).encode())

def validate_ast(a):
    if set(a)!={'actor','action','allowed','object','condition','quantity','unit','object_id'}:raise ValueError('AST keys')
    if a['actor'] not in ACTORS or a['action'] not in ACTIONS or type(a['allowed']) is not bool:raise ValueError('actor/action/allowed')
    if a['object'] not in {'access','pass','locker','desk'} or a['condition'] not in {'none','before','verified','both'}:raise ValueError('object/condition')
    if type(a['quantity']) is not int or not 1<=a['quantity']<=24 or a['unit'] not in {'hours','days'}:raise ValueError('quantity/unit')
    if not isinstance(a['object_id'],str) or not a['object_id']:raise ValueError('object_id')

def make_pair(ast,direction,mode,source_variant,target_variant,identifier):
    validate_ast(ast);source_lang,target_lang=direction.split('-');terms=mode in {'terms','structured'}
    original=render(ast,source_lang,source_variant,ambiguous=True)
    target=render(ast,target_lang,target_variant,terminology=terms)
    contract={'format':'json' if mode=='structured' else 'text','require_terms':terms,'preserve_placeholders':mode in {'placeholders','structured'}}
    if mode=='structured':
        original=canonical({'id':ast['object_id'],'qty':ast['quantity'],'allowed':ast['allowed'],'notice':original})
        target=canonical({'id':ast['object_id'],'qty':ast['quantity'],'allowed':ast['allowed'],'notice':target})
        contract['translate_fields']=['notice']
    inp={'id':identifier,'instruction_lang':'zh' if source_lang=='zh' else 'en','direction':direction,'source':original,'context':CONTEXT[ast['object']][source_lang],
         'glossary':{object_text(ast,source_lang,ambiguous=True):object_text(ast,target_lang,terminology=True)} if terms else {},'output_contract':contract}
    truth={'id':identifier,'instruction_lang':inp['instruction_lang'],'semantic_group':group(ast),'slots':ast,'mode':mode,'reference':target,'source_variant':source_variant,'target_variant':target_variant}
    return inp,truth

def families(split):
    all_combos=list(itertools.product(ACTORS,ACTIONS,[False,True]))
    combos=[c for c in all_combos if (c in VALIDATION if split=='validation' else c in TEST if split=='test' else c not in VALIDATION|TEST)]
    kinds=['access','pass','locker','desk'] if split=='ood' else ['access','pass']
    conditions=['none','before','verified','both'] if split=='ood' else ['none','before','verified']
    return [dict(zip(['actor','action','allowed','object','condition'],(*c,o,k))) for c in combos for o in kinds for k in conditions if split!='ood' or o in {'locker','desk'} or k=='both']

def ood_slice(ast):
    new_object=ast['object'] in {'locker','desk'};compound=ast['condition']=='both'
    return 'both' if new_object and compound else 'object' if new_object else 'condition' if compound else 'in_distribution'

def build_split(split,count,seed):
    # Each mode/direction forms a balanced block of8. IDs use a separate RNG, not semantics.
    if count%8:raise ValueError('split count must be divisible by8')
    rng=random.Random(f'{VERSION}:{seed}:{split}');id_rng=random.Random(f'id-only:{seed}:{split}');pool=families(split);rng.shuffle(pool)
    inputs=[];truths=[];seen=set();attempt=0
    while len(inputs)<count:
        i=len(inputs);mode=['basic','terms','placeholders','structured'][(i//2)%4];direction=['en-zh','zh-en'][i%2]
        selected=[a for a in pool if ood_slice(a)==['condition','object','both'][(i//8)%3]] if split=='ood' else pool
        ast=selected[((i//24 if split=='ood' else i//8)+attempt)%len(selected)].copy();ast.update(quantity=rng.randint(1,24),unit=rng.choice(['hours','days']),object_id=rng.choice(['{booking_id}','{pass_id}']) if mode in {'placeholders','structured'} else f'R{rng.randrange(100):02d}')
        identifier=f'{id_rng.getrandbits(128):032x}'
        inp,truth=make_pair(ast,direction,mode,rng.randrange(2),rng.randrange(2),identifier)
        fingerprint=canonical({k:v for k,v in inp.items() if k!='id'})
        if fingerprint in seen:
            attempt+=1
            if attempt>count*100:raise RuntimeError('insufficient unique data')
            continue
        truth['ood_slice']=ood_slice(ast);seen.add(fingerprint);inputs.append(inp);truths.append(truth)
    return inputs,truths

def write_jsonl(p,rows):
    with p.open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(canonical(row)+'\n')

def build(out,profile='full',seed=17):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);summary={};group_sets={};file_locks=[]
    for split,n in SIZES[profile].items():
        inputs,truth=build_split(split,n,seed);folder=out/split;folder.mkdir()
        write_jsonl(folder/'inputs.jsonl',inputs);write_jsonl(folder/'truth.jsonl',truth)
        if split=='train':write_jsonl(folder/'targets.jsonl',[{k:r[k] for k in ['id','instruction_lang','reference']} for r in truth])
        group_sets[split]={r['semantic_group'] for r in truth}
        summary[split]={'count':n,'semantic_groups':len(group_sets[split]),'directions':dict(Counter(r['direction'] for r in inputs)),'modes':dict(Counter(r['mode'] for r in truth)),'ood_slices':dict(Counter(r['ood_slice'] for r in truth)),'groups':sorted(group_sets[split])}
        for p in sorted(folder.glob('*')):file_locks.append({'path':p.relative_to(out).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size})
    for a,b in itertools.combinations(group_sets,2):
        if group_sets[a]&group_sets[b]:raise AssertionError('semantic family split overlap')
    manifest={'version':VERSION,'profile':profile,'seed':seed,'splits':summary,'files':file_locks,'definition':'finite original bilingual grammar; references are renderer outputs, not model measurements','holdouts':{'validation_combinations':[list(x) for x in sorted(VALIDATION)],'test_combinations':[list(x) for x in sorted(TEST)],'ood':'separate condition-only, object-only, and joint slices; diagnostic8 covers condition only'},'ID_policy':'separate deterministic pseudorandom generator, not hash of target','semantic_group_excludes':['quantity','unit','object_id','surface_variant','direction','mode']}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    return manifest
