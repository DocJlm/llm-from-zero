"""Producer driver. Enforces F transitions and total caps; deliberately imports no independent auditor."""
from counter_io import TOKENS,TOKEN_ID,validate_task,validate_policy,validate_event,prefill_ids,input_hash

def run_producer(task,p,producer,source_kind='scripted_fixture'):
    validate_task(task);validate_policy(p)
    if source_kind not in ('scripted_fixture','analytic_reference','neural'):raise ValueError('producer provenance')
    events=[];visible=[];phase='start';thinking=0;generated=0
    def append(kind,token):
        nonlocal phase,thinking,generated
        item={'seq':len(events),'kind':kind,'token_id':token};validate_event(item,len(events))
        name=TOKENS[token];events.append(item);visible.append(token)
        if kind=='generated':
            generated+=1
            if phase=='think' or (phase=='start' and name=='THINK'):
                if name!='EOS':thinking+=1
        if name=='THINK' and phase=='start':phase='think'
        elif name=='ENDTHINK' and phase=='think':phase='after_think'
        elif name=='ANSWER' and phase in ('start','after_think'):phase='answer'
        elif name=='EOS':phase='done'
    for token in prefill_ids(p):append('prefill',token)
    error=None
    while True:
        if generated>=p['max_new_tokens']:stop='max_new_tokens';break
        if p['mode']=='F' and phase not in ('answer','done') and thinking>=p['thinking_budget']:
            if phase=='think':append('forced',TOKEN_ID['ENDTHINK'])
            append('forced',TOKEN_ID['ANSWER'])
        try:token=producer(tuple(visible))
        except Exception as exc:stop='error';error=type(exc).__name__+': '+str(exc);break
        if type(token) is not int or not 0<=token<len(TOKENS):stop='error';error='producer did not return a valid token ID';break
        append('generated',token)
        if token==TOKEN_ID['EOS']:stop='eos';break
    result={'id':task['id'],'input_hash':input_hash(task),'policy':p,'source_kind':source_kind,'stop_reason':stop,'events':events}
    if error is not None:result['error']=error
    return result
