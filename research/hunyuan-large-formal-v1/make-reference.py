from pathlib import Path
import itertools,json
D=Path(__file__).resolve().parent
def route(policy,mode,cap,seed,suffix):
 pref=[0]*4+([3]*4 if suffix=='one' else [1,2,1,2]);out=[-1]*8;occupied=set()
 def take(i,e):
  slot=next((j for j in range(cap) if (e,j) not in occupied),None)
  if slot is not None:occupied.add((e,slot));out[i]=e;return True
  return False
 def spare(i):
  free=[(e,s) for e in range(4) for s in range(cap) if (e,s) not in occupied]
  if free:e,s=free[(seed+i)%len(free)];occupied.add((e,s));out[i]=e
 if mode=='dropless':out=pref.copy()
 elif policy=='batch':
  for i,e in enumerate(pref):take(i,e)
  if mode=='recycle':
   for i in range(8):
    if out[i]<0:spare(i)
 else:
  for i,e in enumerate(pref):
   if not take(i,e) and mode=='recycle':spare(i)
 return {'chosen':out,'loads':[out.count(e) for e in range(4)],'preferred':pref,'accepted':sum(e>=0 for e in out),'dropped':out.count(-1),'reassigned':sum(e>=0 and e!=pref[i] for i,e in enumerate(out))}
routes=[]
for policy,mode,cap,seed,suffix in itertools.product(['causal','batch'],['dropless','drop','recycle'],range(4),range(4),['one','mixed']):
 x=route(policy,mode,cap,seed,suffix);other=route(policy,mode,cap,seed,'mixed' if suffix=='one' else 'one');x.update(otherPrefix=other['chosen'][:4],prefixChanges=sum(a!=b for a,b in zip(x['chosen'][:4],other['chosen'][:4])),sharedRows=8,totalSlots=None if mode=='dropless' else 4*cap,minimumDrops=0 if mode=='dropless' else max(0,8-4*cap));routes.append({'input':{'policy':policy,'mode':mode,'capacity':cap,'seed':seed,'suffix':suffix},**x})
assert len(routes)==192 and all(r['prefixChanges']==0 for r in routes if r['input']['policy']=='causal') and any(r['prefixChanges']>0 for r in routes if r['input']['policy']=='batch')
kv=[]
for preset,layers,q,h,d in [('small',4,4,2,16),('odd',3,4,2,16),('large',64,80,8,80)]:
 for share,tokens,batch,w,storage,norm in itertools.product([s for s in [1,2,4] if s<=layers],[9,256,262144],[1,2],[2,4],['shared','duplicate'],['shared','layer']):
  owners=list(range(0,layers,share));group=sum(2*batch*tokens*h*d*w for _ in owners);layer=sum(2*batch*tokens*h*d*w for _ in range(layers));mha=sum(2*batch*tokens*q*d*w for _ in range(layers));safe=norm=='shared' or share==1
  kv.append({'input':{'preset':preset,'share':share,'tokens':tokens,'batch':batch,'bytes':w,'storage':storage,'norm':norm},'groups':len(owners),'groupBytes':group,'layerBytes':layer,'mhaBytes':mha,'aliasSafe':safe,'selectedBytes':layer if storage=='duplicate' else (group if safe else None)})
assert len(kv)==384
result={'scope':'Independent Python occupied-slot enumeration and explicit per-group sums; original arithmetic only','routing':routes,'kv':kv}
with (D/'arithmetic-reference.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'routing':len(routes),'kv':len(kv)})
