"""Complete replay and three deliberately wrong rules. No learned model."""
class InputError(ValueError):pass
def fail(code):raise InputError(code)
def field(x,lo,hi,code):
    if type(x) is not int or not lo<=x<hi:fail(code)
    return x-lo
def parse(tokens):
    if not isinstance(tokens,list) or any(type(x) is not int for x in tokens):fail('token_type')
    if not tokens or tokens[0]!=1:fail('missing_BOS')
    events=[];i=1
    while i<len(tokens) and tokens[i]!=5:
        kind=tokens[i];length={3:5,4:4,11:4}.get(kind)
        if length is None:fail('event_kind')
        if i+length>len(tokens):fail('note_truncated' if kind==11 else 'event_length')
        block=tokens[i:i+length]
        if block[-1]!=8:fail('note_truncated' if kind==11 else 'event_length')
        if kind==11:
            a=field(block[1],88,96,'value_range');b=field(block[2],88,96,'value_range');events.append(('NOTE',a,b))
        else:
            e=field(block[1],16,24,'entity_range');r=field(block[2],24,88,'revision_range')
            events.append(('SET',e,r,field(block[3],88,96,'value_range')) if kind==3 else ('CANCEL',e,r))
        i+=length
    if len(tokens)-i!=3 or tokens[i]!=5 or tokens[-1]!=8:fail('query_shape')
    return events,field(tokens[i+1],16,24,'entity_range')
def replay(events,query):
    possible={(x[1],x[2]) for x in events if x[0]=='SET'}
    table={};cancelled=set()
    for event in events:
        if event[0]=='NOTE':continue
        key=event[1:3]
        if event[0]=='SET':
            if key in table:fail('duplicate_SET')
            table[key]=event[3]
        else:
            if key not in table:fail('CANCEL_before_SET' if key in possible else 'CANCEL_missing')
            if key in cancelled:fail('duplicate_CANCEL')
            cancelled.add(key)
    valid=[r for e,r in table if e==query and (e,r) not in cancelled]
    if not valid:return None,None
    revision=max(valid);return table[query,revision],revision
def encode_answer(value,revision):return [6,9 if value is None else 88+value,7,10 if revision is None else 24+revision,2]
def answer_parts(tokens,strict=True):
    if not isinstance(tokens,list) or len(tokens)!=5 or any(type(x) is not int for x in tokens):fail('answer_shape')
    if tokens[0]!=6 or tokens[2]!=7 or tokens[4]!=2:fail('answer_markers')
    value=None if tokens[1]==9 else field(tokens[1],88,96,'answer_value_range')
    revision=None if tokens[3]==10 else field(tokens[3],24,88,'answer_revision_range')
    if strict and ((value is None)!=(revision is None)):fail('answer_UNKNOWN_relation')
    return value,revision
def predict_all(tokens):
    events,query=parse(tokens);value,revision=replay(events,query)
    relevant=[x for x in events if x[0]=='SET' and x[1]==query]
    last=relevant[-1] if relevant else None
    latest=max(relevant,key=lambda x:x[2]) if relevant else None
    return {
        'replay':encode_answer(value,revision),
        'last_arrival':encode_answer(last[3],last[2]) if last else encode_answer(None,None),
        'ignore_cancel':encode_answer(latest[3],latest[2]) if latest else encode_answer(None,None),
        'right_value_last_reference':encode_answer(value,last[2] if last else None),
    }
def score(prediction,truth):
    try:value,ref=answer_parts(prediction,strict=False)
    except InputError:return dict(format_valid=False,value_correct=False,reference_correct=False,exact=False,errors=['answer_shape'])
    expected_value,expected_ref=answer_parts(truth)
    try:answer_parts(prediction);valid=True
    except InputError:valid=False
    vc=value==expected_value;rc=ref==expected_ref
    return dict(format_valid=valid,value_correct=vc,reference_correct=rc,exact=valid and vc and rc,errors=([] if valid else ['format'])+([] if vc else ['value'])+([] if rc else ['reference']))
