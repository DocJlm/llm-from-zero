"""Serializable control state, matching budget_controller without using an answer oracle."""
import math
from counter_io import TOKEN_ID,TOKENS,prefill_ids,validate_event,validate_policy

class Flow:
    def __init__(self,p,events=None,allow_error_tail=False):
        self.policy=validate_policy(p);self.events=[];self.phase='start';self.generated=0;self.thinking=0
        prefix=prefill_ids(p)
        if events is None:
            for token in prefix:self.append('prefill',token)
            return
        if not isinstance(events,list):raise ValueError('event list')
        if len(events)<len(prefix):raise ValueError('missing prefill')
        index=0
        for token in prefix:
            e=events[index];validate_event(e,index)
            if e['kind']!='prefill' or e['token_id']!=token:raise ValueError('prefill identity')
            self.append('prefill',token);index+=1
        while index<len(events):
            if self.terminal() is not None:raise ValueError('events after termination')
            force=self.forced_next()
            for token in force:
                if index>=len(events):raise ValueError('partial forced block')
                e=events[index];validate_event(e,index)
                if e['kind']!='forced' or e['token_id']!=token:raise ValueError('forced event identity')
                self.append('forced',token);index+=1
            if index==len(events):
                if force and allow_error_tail:break
                raise ValueError('forced block missing generated token')
            e=events[index];validate_event(e,index)
            if e['kind']!='generated' or type(e.get('logprob')) not in (int,float) or not math.isfinite(e['logprob']) or e['logprob']>0:raise ValueError('generated token/probability')
            self.append('generated',e['token_id'],e['logprob']);index+=1
        if self.events!=events:raise ValueError('noncanonical queue events')
    def append(self,kind,token,logprob=None):
        e={'seq':len(self.events),'kind':kind,'token_id':token}
        if kind=='generated':e['logprob']=logprob
        validate_event(e,len(self.events));name=TOKENS[token];self.events.append(e)
        if kind=='generated':
            self.generated+=1
            if (self.phase=='think' or self.phase=='start' and name=='THINK') and name!='EOS':self.thinking+=1
        if name=='THINK' and self.phase=='start':self.phase='think'
        elif name=='ENDTHINK' and self.phase=='think':self.phase='after_think'
        elif name=='ANSWER' and self.phase in ('start','after_think'):self.phase='answer'
        elif name=='EOS':self.phase='done'
    def terminal(self):
        if self.phase=='done':return 'eos'
        if self.generated>=self.policy['max_new_tokens']:return 'max_new_tokens'
        return None
    def forced_next(self):
        if self.terminal() is not None:return []
        p=self.policy
        if p['mode']=='F' and self.phase not in ('answer','done') and self.thinking>=p['thinking_budget']:
            return ([TOKEN_ID['ENDTHINK']] if self.phase=='think' else [])+[TOKEN_ID['ANSWER']]
        return []
    def counts(self):
        return {'generated_tokens':self.generated,'forced_tokens':sum(e['kind']=='forced' for e in self.events),'prefill_tokens':sum(e['kind']=='prefill' for e in self.events)}
