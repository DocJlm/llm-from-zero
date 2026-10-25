"""Independent state-table answer checking and output-event audit. Imports no generator/controller/model."""
import collections
from counter_io import TOKENS,TOKEN_ID,OPS,validate_task,validate_policy,validate_event,input_hash,prefill_ids,unique_tasks,policy

# State j stores (j//10, j%10). Each column is an independently constructed operation permutation.
TRANSITIONS={
 'ADD0_1':tuple(((j//10+1)%10)*10+j%10 for j in range(100)),
 'ADD0_3':tuple(((j//10+3)%10)*10+j%10 for j in range(100)),
 'ADD1_1':tuple((j//10)*10+(j%10+1)%10 for j in range(100)),
 'ADD1_3':tuple((j//10)*10+(j%10+3)%10 for j in range(100)),
 'SWAP':tuple((j%10)*10+j//10 for j in range(100)),
 'SUM0':tuple(((j//10+j%10)%10)*10+j%10 for j in range(100))}

def expected(task):
    validate_task(task);state=task['initial'][0]*10+task['initial'][1];trace=[]
    for operation in task['operations']:
        state=TRANSITIONS[operation][state];trace.append([state//10,state%10])
    a,b=divmod(state,10)
    return {'final':[a,b,(a+b+b+b)%10],'states':trace}

def audit_events(events,p,stop_reason):
    validate_policy(p)
    if not isinstance(events,list) or len(events)>1024:raise ValueError('bounded event list required')
    if stop_reason not in ('eos','max_new_tokens','error','timeout','cancelled'):raise ValueError('stop reason')
    errors=[];phase='start';states=[];answer=[];scratch=[];reports=[];reflect_digits=[];reflect_before=None
    trace_fragment=False;reflection_fragments=0;force_pending=False
    counts={'prefill_tokens':0,'forced_tokens':0,'generated_tokens':0,'thinking_tokens':0,'reflection_tokens':0,'answer_tokens':0,'eos_tokens':0,'other_tokens':0}
    lead=[]
    for event in events:
        if isinstance(event,dict) and event.get('kind')=='prefill':lead.append(event.get('token_id'))
        else:break
    if lead!=prefill_ids(p):errors.append('prefill_mismatch')
    for i,event in enumerate(events):
        try:validate_event(event,i)
        except ValueError as exc:
            errors.append(str(exc))
            if isinstance(event,dict) and event.get('kind')=='generated':counts['generated_tokens']+=1;counts['other_tokens']+=1
            elif isinstance(event,dict) and event.get('kind')=='forced':counts['forced_tokens']+=1
            elif isinstance(event,dict) and event.get('kind')=='prefill':counts['prefill_tokens']+=1
            continue
        kind=event['kind'];name=TOKENS[event['token_id']]
        before_thinking=counts['thinking_tokens'];before_generated=counts['generated_tokens']
        must_force=(p['mode']=='F' and before_thinking>=p['thinking_budget'] and phase not in ('answer_a','answer_b','answer_c','eos','done'))
        if kind=='forced':
            counts['forced_tokens']+=1
            desired='ANSWER' if phase in ('start','after_think') or force_pending else 'ENDTHINK'
            if not must_force or before_generated>=p['max_new_tokens'] or name!=desired:errors.append('unauthorized_forced_transition')
            force_pending=name=='ENDTHINK'
        elif kind=='generated':
            if force_pending or must_force:errors.append('missing_forced_transition')
            counts['generated_tokens']+=1
            if name=='EOS':counts['eos_tokens']+=1
            elif phase in ('answer_a','answer_b','answer_c','eos') or (phase in ('start','after_think') and name=='ANSWER'):
                counts['answer_tokens']+=1
            elif phase in ('think','trace_a','trace_b','trace_sep','reflect') or (phase=='start' and name=='THINK'):
                counts['thinking_tokens']+=1
                if phase=='reflect' or name=='REFLECT':counts['reflection_tokens']+=1
            else:counts['other_tokens']+=1
        else:
            counts['prefill_tokens']+=1
            if i>=len(lead):errors.append('late_prefill')
        if phase=='done':errors.append('suffix_after_eos');continue
        # A thought may be ended during an unfinished state/declaration. Keep that incompleteness visible.
        if name=='ENDTHINK' and phase in ('trace_a','trace_b','trace_sep','reflect'):
            if phase=='reflect':reflection_fragments+=1
            else:trace_fragment=True
            scratch=[];phase='after_think';continue
        if phase=='start':
            if name=='THINK':phase='think'
            elif name=='ANSWER':phase='answer_a'
            else:errors.append('expected_think_or_answer')
        elif phase=='think':
            if name=='STATE':scratch=[];phase='trace_a'
            elif name=='REFLECT':reflect_digits=[];reflect_before=before_thinking;phase='reflect'
            elif name=='ENDTHINK':phase='after_think'
            else:errors.append('expected_state_reflect_or_endthink')
        elif phase in ('trace_a','trace_b'):
            if name in tuple(map(str,range(10))):scratch.append(int(name));phase='trace_b' if phase=='trace_a' else 'trace_sep'
            else:errors.append('expected_trace_digit')
        elif phase=='trace_sep':
            if name=='SEP':states.append(scratch[:]);phase='think'
            else:errors.append('expected_trace_separator')
        elif phase=='reflect':
            if name in tuple(map(str,range(10))):
                reflect_digits.append(name)
                if len(reflect_digits)>3:errors.append('reflection_number_too_long')
            elif name=='ENDREFLECT':
                raw=''.join(reflect_digits)
                if not raw or (len(raw)>1 and raw[0]=='0') or len(raw)>3:errors.append('reflection_number_format')
                else:
                    claimed=int(raw);reports.append({'claimed_used':claimed,'actual_before_reflect':reflect_before,'error':claimed-reflect_before})
                phase='think'
            else:errors.append('expected_reflection_digit_or_end')
        elif phase=='after_think':
            if name=='ANSWER':phase='answer_a'
            else:errors.append('expected_answer')
        elif phase in ('answer_a','answer_b','answer_c'):
            if name in tuple(map(str,range(10))):
                answer.append(int(name));phase={'answer_a':'answer_b','answer_b':'answer_c','answer_c':'eos'}[phase]
            else:errors.append('expected_answer_digit')
        elif phase=='eos':
            if name=='EOS':phase='done'
            else:errors.append('expected_eos')
    if force_pending:errors.append('unfinished_forced_transition')
    if counts['generated_tokens']>p['max_new_tokens']:errors.append('generation_cap_exceeded')
    if stop_reason=='eos' and phase!='done':errors.append('eos_claim_without_complete_answer')
    if stop_reason=='max_new_tokens' and counts['generated_tokens']!=p['max_new_tokens']:errors.append('premature_limit_claim')
    if stop_reason!='eos' and phase=='done':errors.append('stop_reason_after_complete_eos')
    assert counts['thinking_tokens']+counts['answer_tokens']+counts['eos_tokens']+counts['other_tokens']==counts['generated_tokens']
    budget=p['thinking_budget']
    return {'format_ok':not errors and phase=='done' and stop_reason=='eos','event_protocol_ok':not errors,'errors':sorted(set(errors)),
      'stop_reason':stop_reason,'phase':phase,'answer':answer if len(answer)==3 else None,'states':states,'trace_fragment':trace_fragment or phase in ('trace_a','trace_b','trace_sep'),
      'reflection_fragments':reflection_fragments+int(phase=='reflect'),'self_reports':reports,'self_report_max_abs_error':max((abs(x['error']) for x in reports),default=None),
      'thinking_budget_exceeded':counts['thinking_tokens']>budget if budget is not None else None,'counts':counts}

def score_one(task,response,expected_policy=None):
    validate_task(task)
    requested=policy() if expected_policy is None else validate_policy(expected_policy)
    base={'id':task['id'],'success':False,'format_ok':False,'answer_correct':False,'trace_prefix_consistent':None,'trace_complete':None,'audit':None}
    if response is None:return {**base,'error':'missing_response'}
    try:
        required={'id','input_hash','policy','source_kind','stop_reason','events'}
        if not isinstance(response,dict) or not required<=set(response) or set(response)-required-{'error'}:raise ValueError('response keys')
        if response['id']!=task['id'] or response['input_hash']!=input_hash(task):raise ValueError('response identity/hash')
        if response['policy']!=requested:raise ValueError('requested policy mismatch')
        if response['source_kind'] not in ('analytic_reference','scripted_fixture','neural'):raise ValueError('source_kind')
        audit=audit_events(response['events'],response['policy'],response['stop_reason'])
        truth=expected(task);observed=audit['states']
        correct=audit['answer']==truth['final']
        return {**base,'success':audit['format_ok'] and correct,'format_ok':audit['format_ok'],'answer_correct':correct,
          'trace_prefix_consistent':len(observed)<=len(truth['states']) and observed==truth['states'][:len(observed)] if observed else None,
          'trace_complete':observed==truth['states'] and not audit['trace_fragment'] if observed else None,
          'source_kind':response['source_kind'],'audit':audit}
    except (ValueError,TypeError,KeyError) as exc:return {**base,'error':str(exc)}

def score(tasks,responses,expected_policy=None):
    requested=policy() if expected_policy is None else validate_policy(expected_policy)
    inputs=unique_tasks(tasks);by_id={};duplicates=set();unknown=[]
    for i,row in enumerate(responses):
        identity=row.get('id') if isinstance(row,dict) else None
        if not isinstance(identity,str) or identity not in inputs:unknown.append(i);continue
        if identity in by_id:duplicates.add(identity)
        else:by_id[identity]=row
    details=[]
    for identity,task in inputs.items():
        row=score_one(task,by_id.get(identity),requested)
        if identity in duplicates:row.update(success=False,error='duplicate_response_id')
        details.append(row)
    successes=sum(r['success'] for r in details);valid=not duplicates and not unknown
    known=[r['audit'] for r in details if r['audit'] is not None]
    return {'submission_valid':valid,'expected_policy':requested,'denominator':len(inputs),'successes':successes,'success_rate':successes/len(inputs) if valid else None,
       'missing':sum(t not in by_id for t in inputs),'duplicate_ids':sorted(duplicates),'unknown_response_rows':unknown,
       'known_generated_tokens':sum(a['counts']['generated_tokens'] for a in known),'unmeasured_rows':len(details)-len(known),
       'format_successes':sum(r['format_ok'] for r in details),'details':details}
