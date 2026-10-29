"""Enumerate all 24 orders; this is a task oracle, not a trained policy."""
from itertools import permutations
from common import config,world_key,world_id,prompt_ids,configuration_id

ORDERS=list(permutations('ABCD'))

def execute(start,add,subtract,order):
    value=start;trace=[]
    for card in order:
        if card=='A':value+=add
        elif card=='B':value-=subtract
        elif card=='C':value*=2
        elif card=='D':
            if value%2:return None
            value//=2
        else:raise ValueError('unknown_card')
        if not 0<=value<=63:return None
        trace.append(value)
    return trace

def build():
    cfg=config();universe=[];eligible=[]
    for start in range(32):
        for add in range(1,8):
            for subtract in range(1,8):
                targets={}
                for order in ORDERS:
                    trace=execute(start,add,subtract,order)
                    if trace is not None:targets.setdefault(trace[-1],[]).append((order,trace))
                base_id=configuration_id(start,add,subtract);target_worlds=[]
                for target,solutions in targets.items():
                    key=world_key(start,add,subtract,target)
                    order,trace=solutions[0]
                    item=dict(**key,world_id=world_id(key),configuration_id=base_id,solution_count=len(solutions),canonical_order=list(order),canonical_trace=trace)
                    universe.append(item);target_worlds.append(item)
                if len(target_worlds)>=4:eligible.append((base_id,sorted(target_worlds,key=lambda w:w['world_id'])[:4]))
    assert len({w['world_id'] for w in universe})==len(universe)>=1024
    eligible.sort(key=lambda x:x[0]);assert len(eligible)>=256
    worlds=[w for base_id,target_worlds in eligible[:256] for w in target_worlds];prompts=[]
    for index,w in enumerate(worlds):
        w['split']='train' if index<768 else 'dev' if index<896 else 'test'
        for locale in cfg['locales']:
            prompts.append(dict(prompt_id=w['world_id']+':'+locale,world_id=w['world_id'],split=w['split'],locale=locale,input_ids=prompt_ids(w,locale)))
    info=dict(universe_worlds=len(universe),eligible_configurations=len(eligible),selected_configurations=256,targets_per_configuration=4,
        configuration_split_counts=cfg['configuration_split_counts'],selected_worlds=len(worlds),selection_salt=cfg['selection_salt'],
        selection='Sort configurations with at least four reachable targets by salted base SHA256; take 256, then four targets by salted world SHA256.',
        world_split_counts=cfg['split_counts'],prompt_split_counts={k:2*v for k,v in cfg['split_counts'].items()},
        held_together='All selected targets, locales, candidates and groups of one start/add/subtract configuration.',random_sampling=False,
        training_eligible_prompts=1536,training_implemented=False)
    return worlds,prompts,info
