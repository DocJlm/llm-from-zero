"""Finite contract checks of the new design, not its full dataset or training."""
import itertools,json
from pathlib import Path
D=Path(__file__).resolve().parent
def replay(events,e):
 table={};cancelled=set()
 for kind,key,rev,value in events:
  k=(key,rev)
  if kind=='SET':
   if k in table:raise ValueError('duplicate_set')
   table[k]=value
  elif kind=='CANCEL':
   if k not in table:raise ValueError('cancel_missing')
   if k in cancelled:raise ValueError('duplicate_cancel')
   cancelled.add(k)
  elif kind=='NOTE':continue
  else:raise ValueError('unknown_kind')
 candidates=[r for key,r in table if key==e and (key,r) not in cancelled]
 if not candidates:return ['UNKNOWN','NONE']
 r=max(candidates);return [table[e,r],r]
def independent(events,e):
 sets=[x for x in events if x[0]=='SET' and x[1]==e]
 removed={x[2] for x in events if x[0]=='CANCEL' and x[1]==e}
 remaining=sorted((x for x in sets if x[2] not in removed),key=lambda x:x[2])
 return [remaining[-1][3],remaining[-1][2]] if remaining else ['UNKNOWN','NONE']
rows=[];mismatch={'last_arrival':0,'ignore_cancel':0,'right_value_wrong_reference':0}
for values in itertools.product(range(2),repeat=4):
 for mask in range(16):
  sets=[('SET',e,r,values[e*2+r]) for e in range(2) for r in range(2)]
  cancels=[('CANCEL',e,r,None) for e in range(2) for r in range(2) if mask&(1<<(e*2+r))]
  for view,events in enumerate([sets+cancels,list(reversed(sets))+cancels]):
   for e in range(2):
    expected=independent(events,e);actual=replay(events,e);assert actual==expected
    assert replay([('NOTE',None,None,7)]+events+[('NOTE',None,None,0)],e)==actual
    last=next(x for x in reversed(events) if x[0]=='SET' and x[1]==e)
    latest=max((x for x in events if x[0]=='SET' and x[1]==e),key=lambda x:x[2])
    guesses={'last_arrival':[last[3],last[2]],'ignore_cancel':[latest[3],latest[2]],'right_value_wrong_reference':[actual[0],last[2]]}
    for k,v in guesses.items():mismatch[k]+=v!=expected
    rows.append(dict(values=values,cancel_mask=mask,view=view,entity=e,expected=expected,guesses=guesses))
assert len(rows)==1024 and all(x>0 for x in mismatch.values())
errors=[]
for events in [[('SET',0,0,0),('SET',0,0,1)],[('CANCEL',0,0,None)],[('SET',0,0,0),('CANCEL',0,0,None),('CANCEL',0,0,None)]]:
 try:replay(events,0)
 except ValueError as e:errors.append(str(e))
assert errors==['duplicate_set','cancel_missing','duplicate_cancel']
H=128;L=4;V=128;dense=3*H*384;moe=3*H*128*9+H*8;active=3*H*128*3+H*8
gqa=2*H*32*(4+2)
mla=H*64+64+64*4*32+H*(32+16)+32+32*4*(16+32)+4*32*H
params={'gqa_dense':L*(gqa+dense+2*H)+H+2*V*H,'mla_dense':L*(mla+dense+2*H)+H+2*V*H,'gqa_moe':L*(gqa+moe+2*H)+H+2*V*H}
assert dense==147456 and moe==443392 and active==148480
bound=1+32*5+32*4+3
assert bound==292 and bound+32*4==420 and bound+256*4==1316 and bound+768*4==3364
out={'passed':True,'micro_worlds':256,'micro_cases':len(rows),'whole_planned_dataset_generated':False,'baseline_mismatches':mismatch,'rejected_invalid_fixtures':errors,'planned_worlds':1024,'planned_cases':32768,'planned_split_questions':{'train':768*8,'dev':128*8,'test':128*8},'input_length_upper_bounds':[292,420,1316,3364],'toy_parameter_estimates':params,'FP32_AdamW_parameter_state_bytes_estimate':{k:16*p for k,p in params.items()},'activation_memory_excluded':True,'training_steps':0,'model_forwards':0}
(D/'design-micro-cases.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
(D/'design-checks-v1.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(out))
