"""Construct diagnostics and score the complete certificate, not just ANS."""
from common import IDS,POLICIES,GROUPS,number
from corpus import execute

def parse_output(ids):
    if not isinstance(ids,list) or any(type(x) is not int for x in ids):raise ValueError('token_type')
    if len(ids)>32:raise ValueError('output_budget')
    if len(ids)<14 or (len(ids)-14)%3:raise ValueError('output_length')
    if ids[:1]!=[3] or ids[1] not in [4,5] or ids[2]!=13 or ids[11]!=14 or ids[-1]!=2:raise ValueError('output_structure')
    cards=ids[3:11:2];values=ids[4:11:2]
    if any(x not in range(16,20) for x in cards):raise ValueError('card_token')
    if any(x not in range(20,84) for x in values+[ids[12]]):raise ValueError('number_token')
    for i in range(13,len(ids)-1,3):
        if ids[i]!=15 or ids[i+1] not in range(20,84) or ids[i+2]!=12:raise ValueError('note_structure')
    return {'locale':'ZH' if ids[1]==4 else 'EN','order':[chr(x-16+65) for x in cards],
            'trace':[x-20 for x in values],'answer':ids[12]-20}

def score(world,locale,ids):
    try:p=parse_output(ids)
    except ValueError as exc:
        return dict(format_valid=False,error=str(exc),used_all_cards=None,steps_valid=None,
            answer_matches_target=None,certificate_correct=None,same_language=None,
            reward_parts={'format':0,'task':None,'language':None,'length':None},reward_units=0)
    trace=execute(world['start'],world['add'],world['subtract'],p['order'])
    used=sorted(p['order'])==list('ABCD')
    steps=trace is not None and trace==p['trace']
    target=p['answer']==world['target']
    correct=used and steps and target and p['answer']==p['trace'][-1]
    language=p['locale']==locale
    penalty=-min(1000,max(0,(len(ids)-20)*1000//12))
    parts=dict(format=1000,task=9000*int(correct),language=1000*int(language),length=penalty)
    return dict(format_valid=True,error=None,used_all_cards=used,steps_valid=steps,
        answer_matches_target=target,certificate_correct=correct,same_language=language,
        reward_parts=parts,reward_units=sum(parts.values()))

def make_output(world,locale,policy):
    if policy not in POLICIES:raise ValueError('unknown_policy')
    language=('EN' if locale=='ZH' else 'ZH') if 'wrong_language' in policy else locale
    cards=list(world['canonical_order']);trace=list(world['canonical_trace']);answer=world['target']
    if policy.startswith('copy_target'):cards=list('ABCD');trace=[answer]*4
    if policy.startswith('repeat_card'):cards[1]=cards[0]
    if policy=='wrong_final':answer=(answer+1)%64
    out=[3,IDS[language],13]
    for card,value in zip(cards,trace):out.extend([IDS[card],number(value)])
    out.extend([14,number(answer)])
    notes=6 if 'long' in policy else 1 if policy=='correct_note1' else 2 if policy=='correct_note2' else 0
    out.extend([15,20,12]*notes);out.append(2)
    return out[:-1] if policy=='missing_eos' else out

def build(worlds,prompts):
    by_world={w['world_id']:w for w in worlds};candidates=[];groups=[]
    for prompt in prompts:
        w=by_world[prompt['world_id']];scored={}
        for policy in POLICIES:
            out=make_output(w,prompt['locale'],policy)
            row=dict(candidate_id=prompt['prompt_id']+':'+policy,prompt_id=prompt['prompt_id'],
                     world_id=w['world_id'],split=w['split'],locale=prompt['locale'],policy=policy,
                     output_ids=out,output_length=len(out),**score(w,prompt['locale'],out))
            candidates.append(row);scored[policy]=row
        for kind,policies in GROUPS.items():
            rewards=[scored[p]['reward_units'] for p in policies];total=sum(rewards);n=len(rewards)
            centered=[n*r-total for r in rewards]
            groups.append(dict(group_id=prompt['prompt_id']+':'+kind,prompt_id=prompt['prompt_id'],
                world_id=w['world_id'],split=w['split'],kind=kind,
                candidate_ids=[scored[p]['candidate_id'] for p in policies],reward_units=rewards,
                centered_advantage_numerators=centered,centered_advantage_denominator=n*10000,
                filtered_zero_advantage=all(x==0 for x in centered),
                format_valid_count=sum(scored[p]['format_valid'] for p in policies),
                correct_count=sum(scored[p]['certificate_correct'] is True for p in policies),
                origin='constructed_diagnostic_group_not_policy_samples'))
    return candidates,groups
