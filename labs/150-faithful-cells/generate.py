import argparse,time
import torch
from common import new_dir,write_json,write_rows,require
from runtime_data import Data
import codec,checkpoint,training,generation,audit
from sampling import Stream

def validate_saved(x,data,public):
    base={'kind','source_sha256','codec_sha256','runtime','dataset_sha256','model_config','target','target_sha256','draft','draft_sha256'}
    extra={'settings','selection','cursor','completed','active','total_committed','counters','origin_training_payload','payload_sha256'}
    require(type(x) is dict and set(x)==base|extra,'generation fields');generation.validate_settings(x['settings']);s=x['settings'];require(x['dataset_sha256']==data.identity,'data identity')
    selection=x['selection'];by_id={r['request_id']:r for r in public};require(type(selection) is list and len(selection)>0 and len(set(selection))==len(selection) and all(i in by_id for i in selection),'public selection')
    cursor=x['cursor'];completed=x['completed'];require(type(cursor) is int and 0<=cursor<=len(selection) and type(completed) is list and len(completed)==cursor,'cursor/completed')
    total=0
    for i,row in enumerate(completed):
        require(type(row) is dict and set(row)=={'request_id','mode','tokens','raw_text','end_reason','sampling_state_sha256'} and row['request_id']==selection[i] and row['mode']==by_id[selection[i]]['mode'],'completed identity')
        ts=row['tokens'];require(type(ts) is list and 0<len(ts)<=s['max_tokens'] and all(type(t) is int and t in codec.ALLOWED for t in ts) and codec.EOS not in ts[:-1],'completed tokens')
        require(ts[-1]==codec.EOS or len(ts)==s['max_tokens'],'completed terminal');require(row['end_reason']==('eos' if ts[-1]==codec.EOS else 'budget'),'completed reason')
        require(row['raw_text']==codec.decode(ts[:-1] if ts[-1]==codec.EOS else ts) and row['sampling_state_sha256']==checkpoint.identity(Stream(s['seed'],row['request_id']).state(len(ts))),'completed raw/sampling');total+=len(ts)
    c=x['counters'];require(type(c) is dict and set(c)==set(generation.counters()) and all(type(v) is int and v>=0 for v in c.values()),'generation counters')
    require(c['target_completed']<=c['target_attempts'] and c['draft_completed']<=c['draft_attempts'] and c['verified_tokens']-c['committed_tokens']==c['discarded_verified_tokens'],'counter consistency')
    target,draft=checkpoint.restore_models(x);target.requires_grad_(False);target.eval()
    if draft is not None:draft.eval()
    require(s['algorithm']!='draft' or draft is not None,'draft unavailable')
    if x['active'] is not None:
        require(cursor<len(selection) and x['active']['finished'] is False,'active beyond selection/already finished');generation.validate_active(x['active'],target,data,by_id[selection[cursor]],s,c);total+=len(x['active']['tokens'])
    require(type(x['total_committed']) is int and x['total_committed']==total==c['committed_tokens'],'committed total')
    require(type(x['origin_training_payload']) is str and len(x['origin_training_payload'])==64,'training origin')
    return target,draft,[by_id[i] for i in selection]

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--checkpoint');p.add_argument('--resume');p.add_argument('--limit',type=int);p.add_argument('--reverse',action='store_true');p.add_argument('--stop-after-tokens',type=int);p.add_argument('--threads',type=int,default=1)
    defaults={'algorithm':'ar','sampling':'greedy','temperature':1.,'seed':150,'max_tokens':256}
    for key,value in defaults.items():p.add_argument('--'+key.replace('_','-'),type=type(value))
    a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(a.threads);torch.use_deterministic_algorithms(True);events=audit.enable(a.data,'generate');data=Data(a.data);public=data.public('test');started=time.perf_counter()
    if a.resume:
        require(not a.checkpoint and a.limit is None and not a.reverse,'resume selection is fixed');x=checkpoint.load(a.resume,'generation150-v1');s=x['settings']
        for key in defaults:require(getattr(a,key) is None or getattr(a,key)==s[key],'resume setting change')
        target,draft,rows=validate_saved(x,data,public);cursor=x['cursor'];completed=x['completed'];active=x['active'];counts=x['counters'];origin=x['origin_training_payload']
    else:
        require(a.checkpoint is not None,'checkpoint required');source=checkpoint.load(a.checkpoint,'training150-v1');target,draft,_=training.validate_training(source,data.identity);training.select_best(source,target,draft);target.requires_grad_(False);target.eval()
        if draft is not None:draft.eval()
        s={key:defaults[key] if getattr(a,key) is None else getattr(a,key) for key in defaults};generation.validate_settings(s);require(s['algorithm']!='draft' or draft is not None,'draft required')
        limit=24 if a.limit is None else a.limit;require(type(limit) is int and 0<=limit<=len(public),'request limit');rows=public[:limit or len(public)]
        if a.reverse:rows=list(reversed(rows))
        cursor=0;completed=[];active=None;counts=generation.counters();origin=source['payload_sha256']
    stop=a.stop_after_tokens;total=sum(len(r['tokens']) for r in completed)+(len(active['tokens']) if active is not None else 0)
    require(stop is None or type(stop) is int and stop>=total,'stop cannot rewind')
    while cursor<len(rows):
        if active is None:active=generation.start(target,data,rows[cursor],s,counts)
        if stop is not None and total>=stop:break
        before=len(active['tokens']);done=sum(len(r['tokens']) for r in completed);local_stop=None if stop is None else stop-done
        generation.step(target,draft,active,s,counts,local_stop);total+=len(active['tokens'])-before
        if active['finished']:completed.append(generation.record(active));cursor+=1;active=None
    x=checkpoint.base_payload('generation150-v1',target,draft,data.identity);x.update(settings=s,selection=[r['request_id'] for r in rows],cursor=cursor,completed=completed,active=active,total_committed=total,counters=counts,origin_training_payload=origin)
    sha=checkpoint.save(out/'checkpoint.pt',x);write_rows(out/'predictions.jsonl',completed);write_json(out/'requests.json',[r['request_id'] for r in rows]);write_json(out/'read-audit.json',events)
    write_json(out/'result.json',{'complete':cursor==len(rows),'requests_completed':cursor,'requests_selected':len(rows),'total_committed':total,'settings':s,'counters':counts,'payload_sha256':sha,'wall_seconds':time.perf_counter()-started,'includes_loading_validation_and_checkpoint_writing':True,'quality_measured':False})
    print({'complete':cursor==len(rows),'requests':cursor,'tokens':total,'counters':counts})
if __name__=='__main__':main()
