"""Independent restricted-grammar semantic scorer. Does not import data/render code."""
from collections import Counter
import json,math,random,re
from protocol_contract import ContractError,align,check_json_contract,strict_json,PLACEHOLDER

# Separately authored interpretation lexicon; no generator or reference translation lookup.
EN_ACTOR={'members':'member','guests':'guest','staff':'staff'}
ZH_ACTOR={'会员':'member','访客':'guest','工作人员':'staff'}
ZH_ACTION={'预约':'reserve','续期':'renew','确认':'confirm','取消':'cancel'}
OBJECTS={
 'en':{'account access':'access','account permission':'access','account entitlement':'access','entry pass':'pass','admission pass':'pass','entry credential':'pass','storage locker':'locker','storage compartment':'locker','locker unit':'locker','study desk':'desk','study seat':'desk','desk place':'desk'},
 'zh':{'账号权限':'access','账户权限':'access','访问许可':'access','通行证':'pass','入场证':'pass','入场凭证':'pass','寄存柜':'locker','储物柜':'locker','储物格':'locker','自习桌':'desk','学习席位':'desk','学习位':'desk'}}
CONDITIONS={
 'en':{'':'none',' This rule applies only before the deadline.':'before',' This rule applies only after identity verification.':'verified',' This rule applies only before the deadline and after identity verification.':'both'},
 'zh':{'':'none','本规则仅在截止时间前适用。':'before','本规则仅在身份核验后适用。':'verified','本规则仅在截止时间前并在身份核验后适用。':'both'}}
IDENTIFIER=r'(?:R[0-9]{2}|\{(?:booking_id|pass_id)\})'

def choices(xs):return '(?:'+'|'.join(re.escape(s) for s in sorted(xs,key=len,reverse=True))+')'
def parse_notice(text,lang):
    """Return recognized slots, or None. Unknown paraphrases are not called factual errors."""
    if not isinstance(text,str) or lang not in OBJECTS:return None
    s=text.strip();obj=choices(OBJECTS[lang]);cond=choices(CONDITIONS[lang])
    if lang=='en':
        actor=r'(?P<actor>Members|Guests|Staff|members|guests|staff)';action=r'(?P<action>reserve|renew|confirm|cancel)'
        tail=rf'the (?P<object>{obj}) (?P<object_id>{IDENTIFIER})'
        p1=rf'{actor} (?P<permission>may|must not) {action} {tail} within (?P<quantity>[1-9][0-9]*) (?P<unit>hours?|days?)\.(?P<condition>{cond})'
        p2=rf'Within (?P<quantity>[1-9][0-9]*) (?P<unit>hours?|days?), {actor} (?P<permission>are allowed to|are not allowed to) {action} {tail}\.(?P<condition>{cond})'
        m=re.fullmatch(p1,s) or re.fullmatch(p2,s)
        if not m:return None
        d=m.groupdict()
        if (int(d['quantity'])==1)==d['unit'].endswith('s'):return None
        if not d['unit'].endswith('s'):d['unit']+='s'
        d['actor']=EN_ACTOR[d['actor'].lower()];d['allowed']=d.pop('permission') in {'may','are allowed to'}
    else:
        actor=rf'(?P<actor>{choices(ZH_ACTOR)})';action=rf'(?P<action>{choices(ZH_ACTION)})';tail=rf'(?P<object>{obj})(?P<object_id>{IDENTIFIER})'
        p1=rf'{actor}(?P<permission>可以|不得)在(?P<quantity>[1-9][0-9]*)(?P<unit>小时|天)内{action}{tail}。(?P<condition>{cond})'
        p2=rf'在(?P<quantity>[1-9][0-9]*)(?P<unit>小时|天)内，(?P<permission>允许|禁止){actor}{action}{tail}。(?P<condition>{cond})'
        m=re.fullmatch(p1,s) or re.fullmatch(p2,s)
        if not m:return None
        d=m.groupdict();d['actor']=ZH_ACTOR[d['actor']];d['action']=ZH_ACTION[d['action']];d['allowed']=d.pop('permission') in {'可以','允许'};d['unit']={'小时':'hours','天':'days'}[d['unit']]
    d['object']=OBJECTS[lang][d['object']];d['condition']=CONDITIONS[lang][d['condition']];d['quantity']=int(d['quantity'])
    return d

def decode_content(inp,response):
    """Return notice and independently checked structural contract."""
    if inp['output_contract']['format']=='json':
        try:
            check=check_json_contract(inp['source'],response,{('notice',)})
            value=strict_json(response)
            text=value.get('notice') if isinstance(value,dict) else None
            return text,check['valid'],check['errors']
        except ContractError as e:return None,False,[str(e)]
    return response, isinstance(response,str) and bool(response.strip()),[]

def score_one(inp,truth,response):
    base={k:inp[k] for k in ['id','instruction_lang','direction']};base.update(semantic_group=truth['semantic_group'],mode=truth['mode'],ood_slice=truth.get('ood_slice','in_distribution'))
    if response is None or response=='':
        return {**base,'status':'missing_output','semantic_known':False,'semantic_pass':None,'structure_pass':False,'term_pass':False,'placeholder_pass':False,'constraint_pass':False,'joint_pass':False,'slots':{},'errors':['missing output']}
    text,structure,errors=decode_content(inp,response);target_lang=inp['direction'].split('-')[1];parsed=parse_notice(text,target_lang)
    slots={k:(parsed[k]==v if parsed else None) for k,v in truth['slots'].items()}
    semantic=all(slots.values()) if parsed else None
    # Term spellings must be realized as the parsed object noun, not merely added elsewhere.
    terms=True
    if inp['output_contract']['require_terms']:
        terms=parsed is not None and all(term in text for term in inp['glossary'].values())
    source_notice=inp['source']
    if inp['output_contract']['format']=='json':source_notice=strict_json(inp['source'])['notice']
    placeholder=isinstance(text,str) and Counter(PLACEHOLDER.findall(source_notice))==Counter(PLACEHOLDER.findall(text))
    # A parseable object_id anchors its position; a moved marker outside the grammar fails joint.
    constraints=bool(structure and terms and placeholder)
    return {**base,'status':'scored' if parsed else 'unknown_grammar','semantic_known':parsed is not None,'semantic_pass':semantic,'structure_pass':structure,'term_pass':terms,'placeholder_pass':placeholder,'constraint_pass':constraints,'joint_pass':bool(semantic and constraints),'slots':slots,'parsed':parsed,'errors':errors}

def score_dataset(inputs,truth,responses):
    by_truth={}
    for t in truth:
        slots=t.get('slots',{})
        expected={'actor','action','allowed','object','condition','quantity','unit','object_id'}
        if set(slots)!=expected or type(slots['allowed']) is not bool or type(slots['quantity']) is not int:raise ContractError('invalid truth schema')
        if slots['actor'] not in {'member','guest','staff'} or slots['action'] not in {'reserve','renew','confirm','cancel'} or slots['object'] not in {'access','pass','locker','desk'}:raise ContractError('invalid truth enum')
        if slots['condition'] not in {'none','before','verified','both'} or slots['unit'] not in {'hours','days'} or not 1<=slots['quantity']<=24:raise ContractError('invalid truth value')
        if not isinstance(slots['object_id'],str) or not re.fullmatch(IDENTIFIER,slots['object_id']):raise ContractError('invalid truth object id')
        if not isinstance(t.get('semantic_group'),str) or not re.fullmatch('[0-9a-f]{64}',t['semantic_group']):raise ContractError('invalid semantic group')
        k=(t['id'],t['instruction_lang'])
        if k in by_truth:raise ContractError('duplicate truth key')
        by_truth[k]=t
    if set(by_truth)!={(i['id'],i['instruction_lang']) for i in inputs}:raise ContractError('truth/input identity mismatch')
    return [score_one(i,by_truth[(i['id'],i['instruction_lang'])],r['response'] if r else None) for i,r in align(inputs,responses)]

def summarize(rows):
    n=len(rows)
    def rate(key):return sum(bool(r.get(key)) for r in rows)/n if n else None
    return {'total':n,'missing':sum(r['status']=='missing_output' for r in rows),'unknown_grammar':sum(r['status']=='unknown_grammar' for r in rows),'recognized':sum(r['semantic_known'] for r in rows),
      'semantic_strict_rate':rate('semantic_pass'),'constraint_rate':rate('constraint_pass'),'joint_rate':rate('joint_pass'),
      'scope':'fixed denominator restricted-grammar joint success; unknown paraphrases tracked separately, not declared factual mistakes',
      'slots':{k:{'correct':sum(r.get('slots',{}).get(k) is True for r in rows),'denominator':n} for k in ['actor','action','allowed','object','condition','quantity','unit','object_id']}}

def group_bootstrap(rows,seed=17,repeats=1000):
    if type(repeats) is not int or repeats<2:raise ValueError('at least two bootstrap draws required')
    groups={}
    for r in rows:groups.setdefault(r['semantic_group'],[]).append(float(r['joint_pass']))
    keys=sorted(groups)
    if len(keys)<2:return {'interval':None,'groups':len(keys),'reason':'at least two independent semantic groups needed'}
    rng=random.Random(seed);values=[]
    for _ in range(repeats):
        sample=[groups[rng.choice(keys)] for _ in keys];values.append(sum(sum(g) for g in sample)/sum(len(g) for g in sample))
    values.sort();return {'interval':[values[int(.025*(repeats-1))],values[int(.975*(repeats-1))]],'groups':len(keys),'repeats':repeats,'seed':seed,'unit':'semantic family, not individual paraphrase or instruction language'}
