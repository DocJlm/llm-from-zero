"""Original checks of detached multi-target KL and the DP tail, no upstream code."""
from pathlib import Path
import hashlib,itertools,json,math,random,sys,time
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;out=D/'indexcache-math-v1.json';assert not out.exists()
start=time.monotonic();rng=random.Random(133);rows=[]
for case in range(24):
 count=[1,2,4][case%3]
 p=torch.tensor([[rng.uniform(.05,1) for _ in range(3)] for _ in range(count)],dtype=torch.float64)
 p=p/p.sum(-1,keepdim=True);mean=p.mean(0);z0=torch.tensor([rng.uniform(-2,2) for _ in range(3)],dtype=torch.float64)
 def loss(z,multi):
  logq=z.log_softmax(-1)
  return (p*(p.log()-logq)).sum(-1).mean() if multi else (mean*(mean.log()-logq)).sum()
 grads=[];values=[];fd=[]
 for multi in [True,False]:
  z=z0.clone().requires_grad_();v=loss(z,multi);v.backward();grads.append(z.grad.tolist());values.append(float(v.detach()))
  thisfd=[]
  for k in range(3):
   delta=torch.zeros(3,dtype=torch.float64);delta[k]=1e-6
   thisfd.append(float((loss(z0+delta,multi)-loss(z0-delta,multi))/2e-6))
  assert max(abs(a-b) for a,b in zip(thisfd,grads[-1]))<2e-8
  fd.append(thisfd)
 assert max(abs(a-b) for a,b in zip(*grads))<1e-12
 gap=float((p*(p.log()-mean.log())).sum(-1).mean())
 assert abs(values[0]-values[1]-gap)<1e-12
 rows.append({'case':case,'teacher_count':count,'teachers':p.tolist(),'q':z0.softmax(-1).tolist(),
              'multi_kl':values[0],'mean_target_kl':values[1],'constant_gap':gap,'gradients':grads,'finite_difference':fd})
# Complete the terminal aggregation missing from the printed DP description.
dp_checks=[]
for n in [4,6,8]:
 s=[[rng.random() for _ in range(n)] for _ in range(n)]
 for m in range(1,n+1):
  def score(full):
   last=0;total=0
   for i in range(n):
    if i in full:last=i
    else:total+=s[i][last]
   return total
  oracle=max(score({0,*rest}) for rest in itertools.combinations(range(1,n),m-1))
  dp={(0,1):0.}
  for k in range(2,m+1):
   for i in range(1,n):
    dp[i,k]=max((dp.get((j,k-1),-math.inf)+sum(s[a][j] for a in range(j+1,i)) for j in range(i)),default=-math.inf)
  value=max(dp.get((i,m),-math.inf)+sum(s[a][i] for a in range(i+1,n)) for i in range(n))
  assert abs(value-oracle)<1e-12
  dp_checks.append({'N':n,'F_count':m,'exhaustive_optimum':oracle,'DP_with_tail':value})
sets=[[0,1],[0,1],[2,3],[2,3],[0,3],[0,3],[1,2],[1,2]];values=[1,0,-1,2];ui=[]
def attend(layer,indices):
 logits=[.1*layer,.4,-.1*layer,.2*layer];w=[math.exp(logits[i]) for i in indices]
 return sum(weight*values[i] for weight,i in zip(w,indices))/sum(w)
for rest in itertools.product('FS',repeat=7):
 pattern='F'+''.join(rest);anchor=0;trace=[]
 for i,kind in enumerate(pattern):
  if kind=='F':anchor=i
  trace.append({'layer':i,'anchor':anchor,'indices':sets[anchor],'own':sets[i],
                'baseline':attend(i,sets[i]),'actual':attend(i,sets[anchor])})
 ui.append({'pattern':pattern,'rows':trace})
j={'scope':'original finite distributions, dynamic programming and scalar attention illustration; no language model',
 'torch':torch.__version__,'python':sys.version,'device':'cpu','seed':133,'KL_cases':rows,'backward_calls':48,
 'finite_difference_components':144,'DP_checks':dp_checks,'index_ui_reference':ui,
 'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'elapsed_seconds':time.monotonic()-start}
out.write_bytes((json.dumps(j,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode());print(json.dumps({'KL_cases':24,'backwards':48,'FD':144,'DP_checks':len(dp_checks),'UI_patterns':128,'result_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}))
