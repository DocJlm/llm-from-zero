"""Batch exercise and causal window routing are deliberately different contracts."""
import math,random,hashlib
from common import require,integer
def validate(scores,valid,capacity):
 require(isinstance(scores,list) and scores and isinstance(scores[0],list) and scores[0],'Nonempty rectangular scores required');e=len(scores[0]);require(integer(capacity,0,10**6),'Capacity out of range')
 require(all(len(r)==e and all(type(x) in [int,float] and math.isfinite(x) for x in r) for r in scores),'Invalid scores');require(isinstance(valid,list) and len(valid)==len(scores) and all(type(x) is bool for x in valid),'Invalid valid mask');return e
def top(row):return max(range(len(row)),key=lambda i:(row[i],-i))
def batch_route(scores,valid,capacity,seed=145):
 e=validate(scores,valid,capacity);loads=[0]*e;chosen=[None]*len(scores);overflow=[];preferred=[]
 for t,row in enumerate(scores):
  p=top(row);preferred.append(p if valid[t] else None)
  if not valid[t]:continue
  if loads[p]<capacity:chosen[t]=p;loads[p]+=1
  else:overflow.append(t)
 slots=[i for i in range(e) for _ in range(capacity-loads[i])];random.Random(seed).shuffle(slots)
 for t,p in zip(overflow,slots):chosen[t]=p;loads[p]+=1
 return {'preferred':preferred,'chosen':chosen,'loads':loads,'overflow_before_recycle':len(overflow),'dropped':sum(v and c is None for v,c in zip(valid,chosen))}
def causal_route(choices,valid,experts,window,capacity,mode,seed,key,state=None):
 require(mode in ['dropless','drop','recycle'],'Unknown routing mode');require(integer(experts,1,64) and integer(window,1,4096) and integer(capacity,0,4096),'Invalid route geometry');require(len(choices)==len(valid) and all(type(v) is bool for v in valid),'Invalid mask');require(all(integer(x,0,experts-1) for x in choices),'Invalid expert id')
 state={'seen':0,'loads':[0]*experts} if state is None else {'seen':state['seen'],'loads':list(state['loads'])};require(integer(state['seen']) and len(state['loads'])==experts and all(integer(x) for x in state['loads']),'Invalid routing state')
 if mode!='dropless':require(all(x<=capacity for x in state['loads']),'Load exceeds capacity')
 chosen=[];traces=[]
 for preferred,is_valid in zip(choices,valid):
  if not is_valid:chosen.append(-1);continue
  pos=state['seen']
  if pos%window==0:state['loads']=[0]*experts
  target=preferred
  if mode!='dropless' and state['loads'][target]>=capacity:
   target=-1
   if mode=='recycle':
    available=[i for i in range(experts) for _ in range(capacity-state['loads'][i])]
    if available:
     counter=f'{seed}|{key}|{pos}'.encode();rng=random.Random(int.from_bytes(hashlib.sha256(counter).digest()[:8],'big'));target=available[rng.randrange(len(available))]
  if target>=0:state['loads'][target]+=1
  traces.append({'position':pos,'preferred':preferred,'chosen':target,'reassigned':target>=0 and target!=preferred});chosen.append(target);state['seen']+=1
 return chosen,state,traces
