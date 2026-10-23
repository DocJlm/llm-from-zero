import argparse,copy,json,collections
from pathlib import Path
from common import fresh,save,digest,encoded,encode,decode,text_units
from data_io import verify_package,visible,answer_keys
from worlds import split_worlds,make_world,tasks
from protocol import POLICIES,validate_response,strict_json,validate_messages,scripted_answer,project,initial,advance,validate_state,run,score

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    manifest=verify_package(args.data);out=fresh(args.output);assignment=split_worlds();seen=set();checked=0;max_prompt=0;response_checks=0
    examples=[]
    for split,count in [('train',128),('dev',64),('test',64)]:
        worlds,requests=visible(args.data,split);keys=answer_keys(args.data,split)
        assert len(worlds)==count and len(requests)==count*8 and not seen.intersection(worlds);seen.update(worlds)
        assert set(keys)=={t['task_id'] for t in requests}
        expected_strata={'complete':112 if split=='train' else 56,'missing':8 if split=='train' else 4,'conflict':8 if split=='train' else 4}
        assert dict(collections.Counter(assignment[w][1] for w in worlds))==expected_strata
        for wid,w in worlds.items():
            assert assignment[wid][0]==split and w==make_world(wid,assignment[wid][1])
            assert len(w['documents'])==12 and {r['id'] for r in w['documents']}=={'d'+str(i) for i in range(12)}
        expected_tasks={t['task_id']:t for w in worlds.values() for t in tasks(w)}
        for t in requests:
            w=worlds[t['world_id']];assert t==expected_tasks[t['task_id']]
            # Separate evidence-based oracle vs construction-time arithmetic key.
            ref=scripted_answer(t['query'],w['documents']);assert ref==keys[t['task_id']]
            assert score(encoded(ref).decode(),keys[t['task_id']])['all']
            tokens=text_units(encoded(ref).decode());assert len(tokens)<=64 and decode(encode(tokens))==tokens
            response_checks+=1
            for policy in POLICIES:
                s=initial(t,w,policy)
                for _ in range(4):s=advance(s,t,w,policy)
                view=project(t,s['messages'],policy);max_prompt=max(max_prompt,len(view['tokens']))
                assert len(view['tokens'])+64<=256 and decode(encode(view['tokens']))==view['tokens'];checked+=1
            if split=='train' and t['view']=='long' and t['query']=='current' and len(examples)<3:examples.append((t,w))
    assert len(seen)==256 and checked==12288 and response_checks==2048
    rejected=[]
    good={'status':'answer','value':12,'evidence':['d0','d1'],'revision':2}
    wrong=[]
    for k,v in [('value',True),('value',1.5),('value',float('nan')),('status','maybe'),('evidence',['d0','d0']),('evidence',['d99']),('evidence','d0'),('revision',True),('revision',3)]:wrong.append((k+'='+repr(v),{**good,k:v}))
    wrong += [('unknown-field',{**good,'extra':0}),('missing-field',{k:v for k,v in good.items() if k!='revision'}),('refuse-nonnull',{**good,'status':'refuse'})]
    for name,obj in wrong:
        try:validate_response(obj)
        except (ValueError,TypeError):rejected.append(name)
        else:raise AssertionError('accepted invalid response '+name)
    for raw in ['{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}','{','']:
        try:strict_json(raw)
        except (ValueError,TypeError):rejected.append(raw)
        else:raise AssertionError('accepted invalid JSON')
    t,w=examples[0];p=POLICIES[1];s=initial(t,w,p)
    for _ in range(4):s=advance(s,t,w,p)
    messages=s['messages'];bad=[]
    x=copy.deepcopy(messages);x[1]['tool_call_id']='c1';bad.append(('swapped-result',x))
    x=copy.deepcopy(messages);x.pop();bad.append(('missing-result',x))
    x=copy.deepcopy(messages);x[2]['id']='c0';x[3]['tool_call_id']='c0';bad.append(('duplicate-call',x))
    x=copy.deepcopy(messages);x[0]['name']='write';bad.append(('unknown-function',x))
    x=copy.deepcopy(messages);x[0]['arguments']['other']='d0';bad.append(('unknown-argument',x))
    x=copy.deepcopy(messages);x[1]['record']['revision']=True;bad.append(('record-bool-revision',x))
    x=copy.deepcopy(messages);x[1]['record']['value']='12';bad.append(('record-wrong-type',x))
    x=copy.deepcopy(messages);x[1]['record']['id']='d11';bad.append(('record-wrong-id',x))
    x=messages[1:];bad.append(('wrong-naive-truncation',x))
    for name,msg in bad:
        try:validate_messages(msg)
        except (ValueError,TypeError):rejected.append(name)
        else:raise AssertionError('accepted invalid messages '+name)
    # Numerical answers can be right while evidence or revision is wrong.
    assert not score(encoded({**good,'evidence':['d2']}).decode(),good)['all']
    assert score(encoded({**good,'evidence':['d2']}).decode(),good)['value']
    assert not score(encoded({**good,'revision':1}).decode(),good)['all']
    restored=0;state_rejections=[]
    for t,w in examples:
        for p in POLICIES:
            final=run(t,w,p);s=initial(t,w,p)
            while True:
                snap=json.loads(encoded(s));assert run(t,w,p,snap)==final;restored+=1
                if s['complete']:break
                s=advance(s,t,w,p)
            for kind in ['counts','identity','done','record','attempt']:
                broken=copy.deepcopy(final)
                if kind=='counts':broken['counts']['tool_calls']-=1
                if kind=='identity':broken['world_sha']='0'*64
                if kind=='done':broken['complete']=False
                if kind=='record':broken['messages'][1]['record']['value']=99
                if kind=='attempt':broken['attempts'][0]['prompt_sha']='0'*64
                try:validate_state(broken,t,w,p)
                except (ValueError,TypeError):state_rejections.append(t['task_id']+'/'+p['id']+'/'+kind)
                else:raise AssertionError('accepted corrupted state')
    result={'passed':True,'worlds':256,'requests':2048,'projected_context_cases':checked,'max_prompt_units':max_prompt,'vocabulary':512,'response_contract_reference_cases':response_checks,'negative_cases':len(rejected),'negative_names':rejected,'JSON_state_restore_boundaries':restored,'corrupted_state_rejections':len(state_rejections),'corrupted_state_names':state_rejections,
            'scope':'Construction arithmetic vs visible evidence oracle;scriptedworkflow/input/restore only;no modeltraining or realmodelresponse','model_forwards':0,'split_manifest_sha':digest(manifest)}
    save(out/'results.json',result);print({k:result[k] for k in ['passed','worlds','requests','projected_context_cases','max_prompt_units','negative_cases','JSON_state_restore_boundaries','corrupted_state_rejections']})
if __name__=='__main__':main()
