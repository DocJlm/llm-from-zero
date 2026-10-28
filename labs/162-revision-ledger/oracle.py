"""Independent parser/set oracle. Does not import generator, rules, or metrics."""
class OracleError(ValueError):pass
def require(condition,code):
    if not condition:raise OracleError(code)
def inspect(ids):
    require(isinstance(ids,list) and all(type(t) is int for t in ids),'token_type')
    require(len(ids)>=4 and ids[0]==1,'input_prefix')
    require(ids[-3]==5 and 16<=ids[-2]<=23 and ids[-1]==8,'query_shape')
    query=ids[-2]-16;body=ids[1:-3];rows=[];pos=0
    while pos<len(body):
        op=body[pos]
        require(op in (3,4,11),'event_kind')
        n=5 if op==3 else 4;part=body[pos:pos+n]
        require(len(part)==n and part[-1]==8,'event_length')
        if op==11:
            require(88<=part[1]<96 and 88<=part[2]<96,'note_values');rows.append(('NOTE',part[1]-88,part[2]-88))
        else:
            require(16<=part[1]<24 and 24<=part[2]<88,'record_domain')
            if op==3:require(88<=part[3]<96,'record_value')
            rows.append(('SET',part[1]-16,part[2]-24,part[3]-88) if op==3 else ('CANCEL',part[1]-16,part[2]-24))
        pos+=n
    sets=[(i,x) for i,x in enumerate(rows) if x[0]=='SET'];cancels=[(i,x) for i,x in enumerate(rows) if x[0]=='CANCEL']
    keys=[x[1:3] for _,x in sets];removed=[x[1:3] for _,x in cancels]
    require(len(set(keys))==len(keys),'duplicate_SET');require(len(set(removed))==len(removed),'duplicate_CANCEL')
    positions={x[1:3]:i for i,x in sets}
    require(all(key in positions for key in removed),'CANCEL_missing')
    require(all(positions[x[1:3]]<i for i,x in cancels),'CANCEL_before_SET')
    relevant=[x for _,x in sets if x[1]==query]
    remaining=sorted([x for x in relevant if x[1:3] not in set(removed)],key=lambda x:x[2])
    value,rev=(remaining[-1][3],remaining[-1][2]) if remaining else (None,None)
    truth=[6,9 if value is None else 88+value,7,10 if rev is None else 24+rev,2]
    all_revs={x[2] for x in relevant};cancel_revs={x[2] for _,x in cancels if x[1]==query}
    flags={
        'all_cancelled':not remaining,
        'only_highest_cancelled':bool(all_revs) and cancel_revs=={max(all_revs)},
        'same_value_different_revision':value is not None and any(x[3]==value and x[2]!=rev for x in relevant),
        'late_lower_revision':bool(relevant) and relevant[-1][2]<max(all_revs),
    }
    return {'query':query,'events':rows,'truth':truth,'flags':flags,'records':{x[1:3]:x[3] for _,x in sets},'cancelled':set(removed)}
def wrong_answers(result):
    rows=[x for x in result['events'] if x[0]=='SET' and x[1]==result['query']]
    def encode(x):return [6,88+x[3],7,24+x[2],2] if x else [6,9,7,10,2]
    last=rows[-1] if rows else None;highest=sorted(rows,key=lambda x:x[2])[-1] if rows else None
    return {'replay':result['truth'],'last_arrival':encode(last),'ignore_cancel':encode(highest),'right_value_last_reference':[6,result['truth'][1],7,24+last[2] if last else 10,2]}
def evaluate(pred,truth):
    shape=isinstance(pred,list) and len(pred)==5 and all(type(t) is int for t in pred)
    if not shape or pred[0]!=6 or pred[2]!=7 or pred[4]!=2 or not (pred[1]==9 or 88<=pred[1]<96) or not (pred[3]==10 or 24<=pred[3]<88):
        return dict(format_valid=False,value_correct=False,reference_correct=False,exact=False,errors=['answer_shape'])
    valid=(pred[1]==9)==(pred[3]==10);vc=pred[1]==truth[1];rc=pred[3]==truth[3]
    return dict(format_valid=valid,value_correct=vc,reference_correct=rc,exact=valid and vc and rc,errors=([] if valid else ['format'])+([] if vc else ['value'])+([] if rc else ['reference']))
