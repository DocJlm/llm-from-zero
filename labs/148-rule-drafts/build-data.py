"""Original deterministic rule worlds. Generator's forward-state evaluator is
independent of oracle.py, which reparses text and searches backward.
"""
import argparse,random
from common import SCHEMA,new_dir,write_json,write_jsonl,digest,file_sha,require
import codec
KEYS=['D0.F','D0.G','D1.F','D1.G']
WRAPPERS=['按记录回答。','只使用下面的规则。','撤销只针对指定事件。','请核对命名空间后作答。']
HELDOUT='记录与查询如下；请保持两个命名空间独立。'
def states(events):
 stacks={k:[] for k in KEYS};dead=set();snapshots=[];cancels=[]
 for i,event in enumerate(events,1):
  if event['op']=='set':stacks[event['key']].append((i,event['a'],event['b']))
  else:dead.add(event['target']);cancels.append((i,event['target']))
  active={key:next((x for x in reversed(stack) if x[0] not in dead),None) for key,stack in stacks.items()};snapshots.append((active.copy(),cancels.copy()))
 return snapshots
def world(rng):
 missing=rng.choice(KEYS);present=[x for x in KEYS if x!=missing];focus=rng.choice(present)
 def event(key):return {'op':'set','key':key,'a':rng.randint(-2,2),'b':rng.randint(-5,5)}
 events=[event(k) for k in present];extra=rng.randint(1,3);pre=rng.randint(0,extra);middle=rng.randint(0,extra-pre)
 for _ in range(pre):events.append(event(rng.choice(present)))
 old=states(events)[-1][0][focus];new=event(focus)
 while (new['a'],new['b'])==old[1:]:new=event(focus)
 events.append(new);changed=len(events)
 for _ in range(middle):events.append(event(rng.choice([k for k in present if k!=focus])))
 events.append({'op':'revoke','target':changed});revoked=len(events)
 for _ in range(extra-pre-middle):events.append(event(rng.choice(present)))
 dsl='\n'.join(f'e{i} SET {e["key"].replace("."," ")} {e["a"]} {e["b"]}' if e['op']=='set' else f'e{i} REVOKE e{e["target"]}' for i,e in enumerate(events,1))
 return events,dsl,focus,missing,changed,revoked
def generator_answer(snapshots,keys,x,n,kind):
 active,revokes=snapshots[n-1];values=[];used=[]
 for key in keys:
  state=active[key]
  if state is None:values.append('NA')
  else:used.append(state[0]);values.append(str(state[0] if kind=='EVENT' else state[1]*x+state[2]))
 cert={'direct':'','brief':'U='+(','.join('e'+str(i) for i in sorted(set(used))) or '-'),'audit':'S='+','.join(k+':'+('e'+str(active[k][0]) if active[k] else '-') for k in KEYS)+';R='+(','.join('e'+str(i)+'>e'+str(j) for i,j in revokes) or '-')}
 return ','.join(values),cert
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=new_dir(args.out);rng=random.Random(148);worlds=[];seen=set()
 while len(worlds)<512:
  events,dsl,focus,missing,changed,revoked=world(rng);key=digest(dsl)
  if key in seen:continue
  seen.add(key);worlds.append((events,dsl,focus,missing,changed,revoked,key))
 rng.shuffle(worlds);pub=[];answers=[];train=[];val=[];wr=[];lengths=[]
 for wi,(events,dsl,focus,missing,changed,revoked,key) in enumerate(worlds):
  split='train' if wi<320 else 'validation' if wi<384 else 'test' if wi<448 else 'heldout_wrapper';wid=f'w{wi:04}';wr.append({'world_id':wid,'split':split,'dsl':dsl,'semantic_sha256':key});snaps=states(events);N=len(events)
  queries=[('CURRENT',[focus],N),('HISTORY',[focus],changed),('PAIR',['D0.'+rng.choice(['F','G'])],N),('EVENT',[focus],N),('REVOKED',[focus],revoked),('MISSING',[missing],N)]
  for qi,(kind,keys,n) in enumerate(queries):
   x=rng.randint(-9,9)
   if kind=='PAIR':func=keys[0][-1];keys=['D0.'+func,'D1.'+func];query=f'PAIR {func} {x} {n}'
   elif kind=='EVENT':query=f'EVENT {focus.replace("."," ")} {n}'
   else:query=f'{"CURRENT" if kind=="MISSING" else kind} {keys[0].replace("."," ")} {x} {n}'
   wrapper=HELDOUT if split=='heldout_wrapper' else rng.choice(WRAPPERS);text=wrapper+'\n'+dsl+'\nQ '+query;qid=f'{wid}-q{qi}'
   row={'id':qid,'world_id':wid,'split':split,'task':kind,'dsl':dsl,'query':query,'wrapper':wrapper,'text':text};pub.append(row)
   answer,certs=generator_answer(snaps,keys,x,n,kind);answers.append({'id':qid,'world_id':wid,'answer':answer,'certificates':certs,'prefix_events':n})
   for mode in codec.MODES:
    ip=codec.prompt(text,mode);target=codec.target(certs[mode],answer,mode);lengths.append({'mode':mode,'prompt':len(ip),'target':len(target),'total':len(ip)+len(target)})
    sample={'id':qid+'-'+mode,'question_id':qid,'world_id':wid,'mode':mode,'input_ids':ip,'target_ids':target}
    if split=='train':train.append(sample)
    elif split=='validation':val.append(sample)
 require(max(x['total'] for x in lengths)<=1024 and max(x['target'] for x in lengths)<=256,'Design length exceeded; revise explicitly, do not truncate')
 for name,rows in [('worlds.jsonl',wr),('public-problems.jsonl',pub),('answers.jsonl',answers),('train.jsonl',train),('validation.jsonl',val)]:write_jsonl(out/name,rows)
 summary={'worlds':512,'questions':len(pub),'all_modes':len(lengths),'train_samples':len(train),'validation_samples':len(val),'max_prompt':max(x['prompt'] for x in lengths),'max_target':max(x['target'] for x in lengths),'max_total':max(x['total'] for x in lengths),'by_mode':{m:{k:max(x[k] for x in lengths if x['mode']==m) for k in ['prompt','target','total']} for m in codec.MODES},'world_split':{'train':320,'validation':64,'test':64,'heldout_wrapper':64},'semantic_world_hash':'Canonical exact event DSL; coefficient/local words may repeat','quality_results':None}
 write_json(out/'summary.json',summary);write_json(out/'MANIFEST.json',{'schema':SCHEMA,'data_version':'v2-no-missing-label-in-input','codec':codec.IDENTITY,'seed':148,'files':{name:file_sha(out/name) for name in ['worlds.jsonl','public-problems.jsonl','answers.jsonl','train.jsonl','validation.jsonl','summary.json']},'generator_source':file_sha(__file__),'source_license':'Original book code; see SOURCES.md'});print(summary)
if __name__=='__main__':main()
