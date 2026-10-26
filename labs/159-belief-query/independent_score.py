"""Replay/evaluate without importing the environment, generator or strategy.

Common utilities provide identities/file shapes only. Truth, support, parsing,
event sequencing and budget accounting are implemented here independently.
"""
from itertools import product
from common import TOKENS,canonical,digest,public_hash,world_hash,validate_world,validate_policy,unique_rows

def compatible_worlds(row):return tuple(product(*(range(b['interval'][0],b['interval'][1]+1)for b in row['boxes'])))
def label(row,values):return sum(values)<=row['total_limit']and sum(values[i]for i,b in enumerate(row['boxes'])if b['marked'])>=row['marked_minimum']
def support(row,worlds):
    labels=[label(row,w)for w in worlds]
    if not labels:raise ValueError('empty evidence set')
    return 'PASS'if all(labels)else'FAIL'if not any(labels)else'UNRESOLVED'
def _shape_event(event,seq,kind,source,**payload):
    expected={'seq':seq,'kind':kind,'source':source,**payload}
    if canonical(event)!=canonical(expected):raise ValueError('event mismatch: '+kind)
def score_one(row,world,response,policy):
    validate_world(row,world);validate_policy(policy)
    base={'id':row['id'],'truth_correct':False,'evidence_sufficient':False,'format_complete':False,
          'condition_match':False,'budget_compliant':False,'thought_consistent':False,'verified_success':False,
          'answer':None,'script_tokens':None,'thinking_script_tokens':None,'charged_queries':None,'reason':None}
    try:
        if not isinstance(response,dict)or set(response)!={'id','version','public_hash','world_hash','policy','source_kind','events','stop_reason','accounting'}:raise ValueError('response fields')
        if (response['id']!=row['id']or response['version']!='belief-query-v1'or response['public_hash']!=public_hash(row)or
            response['world_hash']!=world_hash(world)or canonical(response['policy'])!=canonical(policy) or response['source_kind']!='analytic_reference'):raise ValueError('request binding')
        base['condition_match']=True
        events=response['events']
        if not isinstance(events,list):raise ValueError('event list')
        intervals=[b['interval'][:]for b in row['boxes']];worlds=compatible_worlds(row);opened=set()
        tokens=thinking=queries=commands=successful=version=rejections=0
        state='view';pending=None;buf=[];inside=False;thought_ok=True;finished=False;answer=None;reason=None
        for seq,e in enumerate(events):
            if not isinstance(e,dict)or e.get('seq')!=seq or type(e.get('seq'))is not int:raise ValueError('event sequence')
            if finished:raise ValueError('events after finish')
            if state=='view':
                view={'intervals':[x[:]for x in intervals],'marked':[b['marked']for b in row['boxes']],
                      'total_limit':row['total_limit'],'marked_minimum':row['marked_minimum'],
                      'remaining_queries':policy['query_budget']-queries,'remaining_total_tokens':policy['total_token_budget']-tokens,
                      'remaining_thinking_tokens':policy['thinking_token_budget']-thinking}
                _shape_event(e,seq,'policy_input','environment',view=view,sha256=digest(view));state='tokens';buf=[];inside=False
                continue
            if state=='observation':
                _shape_event(e,seq,'observation','environment',result=pending,state_version=version)
                if pending['ok']:worlds=tuple(w for w in worlds if w[pending['index']]==pending['value'])
                state='view';continue
            if state=='finish':
                _shape_event(e,seq,'finish','controller',reason=pending['reason'],answer=pending['answer'],blocked_token=None)
                finished=True;reason=pending['reason'];answer=pending['answer'];continue
            if state!='tokens':raise ValueError('replay state')
            if e.get('kind')=='finish':
                reason=e.get('reason');blocked=e.get('blocked_token')
                if reason=='incomplete_action':
                    if blocked is not None:raise ValueError('incomplete blocked token')
                elif reason in ['total_token_budget','thinking_token_budget']:
                    if type(blocked)is not int or not 0<=blocked<64:raise ValueError('blocked token range')
                    if reason=='total_token_budget':
                        if tokens!=policy['total_token_budget']:raise ValueError('early total truncation')
                    elif (tokens==policy['total_token_budget']or thinking!=policy['thinking_token_budget']or not(inside or TOKENS[blocked]=='THINK')):raise ValueError('early/wrong thought truncation')
                else:raise ValueError('unexpected finish')
                _shape_event(e,seq,'finish','controller',reason=reason,answer=None,blocked_token=blocked)
                finished=True;continue
            token=e.get('token_id')
            if type(token)is not int or not 0<=token<64:raise ValueError('token id')
            _shape_event(e,seq,'token','analytic_reference',token_id=token)
            word=TOKENS[token];is_thinking=inside or word=='THINK'
            if tokens>=policy['total_token_budget']or(is_thinking and thinking>=policy['thinking_token_budget']):raise ValueError('budget overrun')
            tokens+=1;thinking+=is_thinking;buf.append(word)
            if word=='THINK':inside=True
            elif word=='ENDTHINK':inside=False
            if word!='EOS':continue
            commands+=1;words=buf[:];parsed=None
            if policy['thought_mode']=='bounds':
                valid_prefix=(len(words)>=7 and words[0:2]==['THINK','BOUNDS']and words[6]=='ENDTHINK'and all(w in ['N'+str(i)for i in range(13)]for w in words[2:6]))
                if valid_prefix:
                    computed=[sum(x[0]for x in intervals),sum(x[1]for x in intervals),
                              sum(x[0]for i,x in enumerate(intervals)if row['boxes'][i]['marked']),
                              sum(x[1]for i,x in enumerate(intervals)if row['boxes'][i]['marked'])]
                    thought_ok=thought_ok and [int(w[1:])for w in words[2:6]]==computed
                    words=words[7:]
                else:words=[]
            if len(words)==3 and words[0]=='ANSWER'and words[1]in ['PASS','FAIL','UNKNOWN']and words[2]=='EOS':parsed=('answer',words[1])
            elif len(words)==3 and words[0]=='OPEN'and words[1]in ['I'+str(i)for i in range(6)]and words[2]=='EOS':parsed=('open',int(words[1][1:]))
            if parsed and parsed[0]=='answer':pending={'reason':'answer','answer':parsed[1]};state='finish';continue
            if queries==policy['query_budget']:
                rejections+=1;pending={'reason':'query_budget','answer':None};state='finish';continue
            queries+=1
            if parsed is None:pending={'ok':False,'error':'invalid_action'}
            else:
                index=parsed[1]
                if index>=len(intervals):pending={'ok':False,'error':'invalid_index','index':index}
                elif index in opened:pending={'ok':False,'error':'repeated_index','index':index}
                else:
                    observed=world['values'][index];intervals[index]=[observed,observed];opened.add(index);version+=1;successful+=1
                    pending={'ok':True,'index':index,'value':observed}
            state='observation'
        if not finished:raise ValueError('missing terminal finish')
        accounting={'script_tokens':tokens,'thinking_script_tokens':thinking,'charged_queries':queries,
                    'completed_command_attempts':commands,'successful_observations':successful,
                    'query_budget_rejections':rejections,'state_version':version,'neural_generated_tokens':0}
        if canonical(response['accounting'])!=canonical(accounting) or response['stop_reason']!=reason:raise ValueError('self accounting mismatch')
        truth='PASS'if label(row,world['values'])else'FAIL';supported=support(row,worlds)
        correct=answer==truth;sufficient=answer==supported and supported!='UNRESOLVED'
        base.update(truth_correct=correct,evidence_sufficient=sufficient,format_complete=reason=='answer',budget_compliant=True,
                    thought_consistent=thought_ok,answer=answer,script_tokens=tokens,thinking_script_tokens=thinking,charged_queries=queries,
                    reason=reason,remaining_worlds=len(worlds),support=supported,verified_success=correct and sufficient and reason=='answer'and thought_ok)
    except (ValueError,KeyError,TypeError,IndexError)as error:base['reason']='invalid_response: '+str(error)
    return base

def evaluate(inputs,world_rows,responses,policy):
    validate_policy(policy);ins=unique_rows(inputs);worlds=unique_rows(world_rows)
    if set(ins)!=set(worlds):raise ValueError('private worlds must match all expected ids')
    for id,row in ins.items():validate_world(row,worlds[id])
    try:
        outputs=unique_rows(responses)
        if not set(outputs)<=set(ins):raise ValueError('unknown response id')
    except ValueError as error:
        return {'valid_submission':False,'denominator':len(ins),'verified_successes':None,'verified_rate':None,'error':str(error),'rows':[]}
    rows=[]
    for id,row in ins.items():
        if id not in outputs:rows.append({'id':id,'verified_success':False,'reason':'missing','answer':None,'script_tokens':None,'thinking_script_tokens':None,'charged_queries':None})
        else:rows.append(score_one(row,worlds[id],outputs[id],policy))
    success=sum(x['verified_success']for x in rows)
    unknown=sum(x['script_tokens']is None for x in rows)
    known_tokens=sum(x['script_tokens']for x in rows if x['script_tokens']is not None)
    known_queries=sum(x['charged_queries']for x in rows if x['charged_queries']is not None)
    return {'valid_submission':True,'denominator':len(ins),'received':len(outputs),'missing':len(ins)-len(outputs),
            'verified_successes':success,'verified_rate':success/len(ins)if ins else None,
            'truth_correct':sum(x.get('truth_correct',False)for x in rows),
            'script_tokens':known_tokens if not unknown else None,'charged_queries':known_queries if not unknown else None,
            'known_script_tokens':known_tokens,'known_charged_queries':known_queries,
            'cost_unknown_rows':unknown,'neural_generated_tokens':0,'rows':rows}
