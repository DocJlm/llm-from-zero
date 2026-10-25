"""Explicitly synthetic producer fixtures. They demonstrate contracts, never model ability."""
from counter_io import TOKEN_ID,policy
from generate_data import reference,trace_ids,answer_ids

def sequence_producer(ids):
    iterator=iter(ids)
    return lambda prefix:next(iterator)

def oracle_producer(task,style='trace'):
    truth=reference(task);whole=trace_ids(truth) if style=='trace' else answer_ids(truth)
    def next_id(prefix):
        # An external F transition changes the continuation. This oracle has access to exact arithmetic.
        if TOKEN_ID['ANSWER'] in prefix:
            tail=list(prefix)[list(prefix).index(TOKEN_ID['ANSWER'])+1:]
            answer=answer_ids(truth)[1:]
            if tail!=answer[:len(tail)] or len(tail)>=len(answer):raise ValueError('script answer prefix')
            return answer[len(tail)]
        if prefix and prefix[-1]==TOKEN_ID['ENDTHINK']:return TOKEN_ID['ANSWER']
        if list(prefix)!=whole[:len(prefix)]:raise ValueError('script trace prefix')
        return whole[len(prefix)]
    return next_id

def policies():
    out={'U':policy('U')}
    for budget in [0,16,32,64]:
        out['S-'+str(budget)]=policy('S',budget)
        out['F-'+str(budget)]=policy('F',budget)
        out['H-'+str(budget)]=policy('H',max_new_tokens=budget)
    return out
