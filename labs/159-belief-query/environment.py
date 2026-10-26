"""Authoritative finite environment and external budget controller.

Only analytic-reference token streams are implemented. Counts are delivered
script tokens; no neural sampling probabilities or neural throughput exist.
"""
from copy import deepcopy
from common import (TOKENS,TOKEN_ID,digest,public_hash,world_hash,validate_world,
                    validate_policy,visible_view)

def parse_action(ids,thought_mode):
    words=[TOKENS[i]for i in ids]
    if thought_mode=='bounds':
        if (len(words)<7 or words[:2]!=['THINK','BOUNDS']or words[6]!='ENDTHINK' or
            any(x not in ['N'+str(i)for i in range(13)]for x in words[2:6])):return None
        words=words[7:]
    if len(words)==3 and words[0]=='OPEN'and words[1]in ['I'+str(i)for i in range(6)]and words[2]=='EOS':return ('open',int(words[1][1:]))
    if len(words)==3 and words[0]=='ANSWER'and words[1]in ['PASS','FAIL','UNKNOWN']and words[2]=='EOS':return ('answer',words[1])
    return None

class Session:
    def __init__(self,row,world,policy):
        validate_world(row,world);validate_policy(policy)
        self.row=deepcopy(row);self.world=deepcopy(world);self.policy=deepcopy(policy)
        self.intervals=[b['interval'][:]for b in row['boxes']];self.opened=set();self.events=[]
        self.tokens=self.thinking=self.queries=self.commands=self.successful_observations=self.budget_rejections=self.version=0
        self.reason=None;self.answer=None
    def emit(self,kind,source,**kw):self.events.append({'seq':len(self.events),'kind':kind,'source':source,**kw})
    def view(self):return visible_view(self.row,self.intervals,self.queries,self.tokens,self.thinking,self.policy)
    def end(self,reason,answer=None,blocked_token=None):
        self.reason=reason;self.answer=answer
        self.emit('finish','controller',reason=reason,answer=answer,blocked_token=blocked_token)
    def submit(self,ids):
        if self.reason is not None:raise ValueError('session already finished')
        if not isinstance(ids,list)or any(type(x)is not int or not 0<=x<64 for x in ids):raise ValueError('token ids must be integers in0..63')
        if TOKEN_ID['EOS']in ids[:-1]:raise ValueError('one command proposal per submit')
        view=self.view();self.emit('policy_input','environment',view=view,sha256=digest(view))
        buf=[];inside=False
        for token in ids:
            is_thinking=inside or token==TOKEN_ID['THINK']
            if self.tokens==self.policy['total_token_budget']:
                self.end('total_token_budget',blocked_token=token);return
            if is_thinking and self.thinking==self.policy['thinking_token_budget']:
                self.end('thinking_token_budget',blocked_token=token);return
            self.tokens+=1;self.thinking+=is_thinking
            self.emit('token','analytic_reference',token_id=token);buf.append(token)
            if token==TOKEN_ID['THINK']:inside=True
            elif token==TOKEN_ID['ENDTHINK']:inside=False
            if token!=TOKEN_ID['EOS']:continue
            self.commands+=1;action=parse_action(buf,self.policy['thought_mode'])
            if action and action[0]=='answer':self.end('answer',answer=action[1]);return
            if self.queries==self.policy['query_budget']:
                self.budget_rejections+=1;self.end('query_budget');return
            self.queries+=1
            if action is None:result={'ok':False,'error':'invalid_action'}
            else:
                i=action[1]
                if i>=len(self.intervals):result={'ok':False,'error':'invalid_index','index':i}
                elif i in self.opened:result={'ok':False,'error':'repeated_index','index':i}
                else:
                    value=self.world['values'][i];self.intervals[i]=[value,value];self.opened.add(i)
                    self.version+=1;self.successful_observations+=1;result={'ok':True,'index':i,'value':value}
            self.emit('observation','environment',result=result,state_version=self.version)
            return
        self.end('incomplete_action')
    def response(self):
        if self.reason is None:raise ValueError('session not finished')
        return {'id':self.row['id'],'version':'belief-query-v1','public_hash':public_hash(self.row),'world_hash':world_hash(self.world),
                'policy':deepcopy(self.policy),'source_kind':'analytic_reference','events':deepcopy(self.events),'stop_reason':self.reason,
                'accounting':{'script_tokens':self.tokens,'thinking_script_tokens':self.thinking,'charged_queries':self.queries,
                              'completed_command_attempts':self.commands,'successful_observations':self.successful_observations,
                              'query_budget_rejections':self.budget_rejections,'state_version':self.version,'neural_generated_tokens':0}}

def run_reference(row,world,policy):
    from strategies import choose
    session=Session(row,world,policy)
    while session.reason is None:
        session.submit(choose(session.view(),policy['strategy'],policy['thought_mode']))
    return session.response()
