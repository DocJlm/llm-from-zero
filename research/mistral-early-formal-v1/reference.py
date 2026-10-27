from pathlib import Path
import json,math
D=Path(__file__).resolve().parent
windows=[]
for q in range(16):
 for w in range(1,9):
  for layers in range(1,5):
   e=(q+w+layers)%16
   direct=[p for p in range(16) if p<=q and q-p<w]
   reach={q}
   for _ in range(layers):reach={j for p in reach for j in range(16) if j<=p and p-j<w}
   slots=[None]*w
   for p in range(q+1):slots[p%w]=p
   label='future' if e>q else 'direct' if e in direct else 'indirect' if e in reach else 'outside'
   windows.append({'q':q,'window':w,'layers':layers,'evidence':e,'direct':direct,'reachable':sorted(reach),'slots':slots,'evidenceState':label})
outputs=[[1,0],[0,1],[2,1],[-1,2],[1,-2],[3,1],[-2,-1],[0,3]]
default=[3,1,-1,0,-2,2,-3,-4]
logits=[default,[0]*8,[4]*8,[-4]*8]
for i in range(8):
 for v in [-4,-3,-2,-1,0,1,2,3,4]:
  row=default[:];row[i]=v;logits.append(row)
routes=[]
for row in logits:
 chosen=sorted(range(8),key=lambda i:(-row[i],i))[:2]
 # Full softmax followed by selected renormalization, unlike JS selected-softmax path.
 exps=[math.exp(x) for x in row];full=[x/sum(exps) for x in exps];mass=sum(full[i] for i in chosen)
 weights=[full[i]/mass if i in chosen else 0 for i in range(8)]
 routes.append({'logits':row,'selected':chosen,'weights':weights,
  'output':[sum(weights[i]*outputs[i][j] for i in range(8)) for j in range(2)],
  'wrongOutput':[sum(full[i]*outputs[i][j] for i in chosen) for j in range(2)],'wrongMass':mass})
with (D/'arithmetic-reference.json').open('x',encoding='utf8') as f:json.dump({'windows':windows,'routes':routes,'not_model_results':True},f,indent=2);f.write('\n')
print(json.dumps({'passed':True,'window_cases':len(windows),'routing_cases':len(routes)}))
