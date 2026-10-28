"""Original discrete worlds and deterministic views; answers use replay only."""
import random
from common import digest_json,SLICES,VIEWS
from rules import parse,replay,encode_answer
def derive(seed,attempt,domain):return int(digest_json([seed,attempt,domain]),16)
def generate_worlds(config):
    rng=random.Random(config['seed']);seen=set();worlds=[];attempts=0;duplicates=0
    while len(worlds)<config['worlds']:
        attempt=attempts;attempts+=1;records=[]
        for entity in range(8):
            revisions=sorted(rng.sample(range(64),4));values=[rng.randrange(8) for _ in range(4)];mask=rng.randrange(16)
            records.extend({'entity':entity,'revision':revision,'value':value,'cancelled':bool(mask&(1<<i))} for i,(revision,value) in enumerate(zip(revisions,values)))
        wid=digest_json({'records':records})
        if wid in seen:duplicates+=1;continue
        seen.add(wid);worlds.append({'world_id':wid,'construction_index':attempt,'records':records})
    worlds.sort(key=lambda x:x['world_id']);offset=0
    for split,count in config['split_worlds'].items():
        for w in worlds[offset:offset+count]:w['split']=split
        offset+=count
    if offset!=len(worlds):raise ValueError('split_world_count')
    return worlds,{'attempts':attempts,'duplicate_rejections':duplicates,'accepted_worlds':len(worlds)}
def base_events(world):
    sets=[('SET',r['entity'],r['revision'],r['value']) for r in world['records']]
    cancels=[('CANCEL',r['entity'],r['revision']) for r in world['records'] if r['cancelled']]
    return sets+cancels
def shuffled_events(world,seed):
    rng=random.Random(derive(seed,world['construction_index'],'topological-V1'))
    pending=base_events(world);done=set();ordered=[]
    while pending:
        choices=[i for i,e in enumerate(pending) if e[0]=='SET' or e[1:3] in done]
        event=pending.pop(choices[rng.randrange(len(choices))]);ordered.append(event)
        if event[0]=='SET':done.add(event[1:3])
    return ordered
def notes(events,count,seed,attempt,view):
    # Positions and payloads use separate streams, neither accepts the answer.
    positions=random.Random(derive(seed,attempt,view+'-NOTE-positions'))
    payload=random.Random(derive(seed,attempt,view+'-NOTE-payload'))
    gaps=[[] for _ in range(len(events)+1)]
    for _ in range(count):gaps[positions.randrange(len(gaps))].append(('NOTE',payload.randrange(8),payload.randrange(8)))
    result=[]
    for i,gap in enumerate(gaps):
        result.extend(gap)
        if i<len(events):result.append(events[i])
    return result
def encode_events(events):
    ids=[1]
    for e in events:
        if e[0]=='SET':ids.extend([3,16+e[1],24+e[2],88+e[3],8])
        elif e[0]=='CANCEL':ids.extend([4,16+e[1],24+e[2],8])
        elif e[0]=='NOTE':ids.extend([11,88+e[1],88+e[2],8])
        else:raise ValueError('unrecognized_generator_event')
    return ids
def cases_for_world(world,config):
    v1=shuffled_events(world,config['seed'])
    views={'V0':base_events(world),'V1':v1,'V2':notes(v1,32,config['seed'],world['construction_index'],'V2'),'V3':notes(v1,256,config['seed'],world['construction_index'],'V3')}
    for view in VIEWS:
        prefix=encode_events(views[view])
        for entity in range(8):
            ids=prefix+[5,16+entity,8];events,q=parse(ids);value,revision=replay(events,q)
            relevant=[e for e in events if e[0]=='SET' and e[1]==entity];cancelled={e[2] for e in events if e[0]=='CANCEL' and e[1]==entity}
            maxrev=max(e[2] for e in relevant)
            slices={'all_cancelled':value is None,'only_highest_cancelled':cancelled=={maxrev},'same_value_different_revision':value is not None and any(e[3]==value and e[2]!=revision for e in relevant),'late_lower_revision':relevant[-1][2]<maxrev}
            yield {'case_id':f'{world["world_id"]}:{view}:E{entity}','world_id':world['world_id'],'split':world['split'],'view':view,'entity':entity,'input_ids':ids,'answer_ids':encode_answer(value,revision),'slices':slices,'train_eligible':world['split']=='train' and view!='V3'}
