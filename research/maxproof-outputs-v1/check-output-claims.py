"""Exact, bounded checks of adopted appendix claims, not contest regrading."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product,combinations,permutations
from functools import cache
from math import gcd,isqrt
import json,hashlib,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;groups={};start=time.time()
def encode(x):
 if isinstance(x,F):return str(x)
 if isinstance(x,dict):return {str(k):encode(v) for k,v in x.items()}
 if isinstance(x,(tuple,list,set)):return [encode(v) for v in x]
 return x
def save():
 (D/'output-claims-check-v2.json').write_text(json.dumps(encode({'passed':False,'scope':'Bounded exact arithmetic only; no full independent contest scoring.','groups':groups}),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def done(name,result):groups[name]=result;save();print(name,flush=True)
assert not (D/'output-claims-check-v2.json').exists()

# IMO P1: exact constructions and complete geometric incidence classes at n=3.
def sunny(line):a,b,c=line;return a!=0 and b!=0 and a!=b
def line(p,q):
 a=q[1]-p[1];b=p[0]-q[0];c=a*p[0]+b*p[1];g=gcd(gcd(abs(a),abs(b)),abs(c));a,b,c=a//g,b//g,c//g
 if a<0 or a==0 and b<0:a,b,c=-a,-b,-c
 return a,b,c
constructions=[]
for n,k in product(range(3,31),[0,1,3]):
 pts=[(a,b) for a in range(1,n+1) for b in range(1,n+2-a)]
 if k==0:ls=[(1,0,i) for i in range(1,n+1)]
 elif k==1:ls=[(1,0,i) for i in range(1,n)]+[line((n,1),(1,2))]
 else:ls=[(1,0,i) for i in range(1,n-2)]+[(1,-1,n-3),(1,2,n+2),(2,1,2*n-1)]
 assert len(ls)==len(set(ls))==n and sum(sunny(x) for x in ls)==k
 assert all(any(a*x+b*y==c for a,b,c in ls) for x,y in pts)
 constructions.append({'n':n,'sunny':k,'points':len(pts)})
pts=[(1,1),(1,2),(1,3),(2,1),(2,2),(3,1)];pair_lines={line(p,q) for p,q in combinations(pts,2)}
classes={(sum(1<<i for i,(x,y) in enumerate(pts) if a*x+b*y==c),sunny((a,b,c))) for a,b,c in pair_lines}
non_sunny_lines={(1,0,x) for x,y in pts}|{(0,1,y) for x,y in pts}|{(1,1,x+y) for x,y in pts}
classes|={(sum(1<<i for i,(x,y) in enumerate(pts) if a*x+b*y==c),False) for a,b,c in non_sunny_lines}
classes|={(1<<i,True) for i in range(6)}|{(0,True),(0,False)}
cover_counts={}
for triple in combinations(sorted(classes),3):
 if triple[0][0]|triple[1][0]|triple[2][0]==63:
  k=sum(x[1] for x in triple);cover_counts[k]=cover_counts.get(k,0)+1
assert set(cover_counts)=={0,1,3}
collinear=[{'line':l,'points':[p for p in pts if l[0]*p[0]+l[1]*p[1]==l[2]]} for l in pair_lines if sum(l[0]*p[0]+l[1]*p[1]==l[2] for p in pts)>=3]
assert len(collinear)==3 and all(not sunny(x['line']) for x in collinear)
done('IMO-P1',{'constructions':constructions,'n3_incidence_classes':[{'mask':m,'sunny':s} for m,s in sorted(classes)],'n3_incidence_class_cover_counts':cover_counts,'three_collinear_lines':collinear,'finding':'p35 says all triples lie on x+y=4; x=1 and y=1 are also triples. Needed weaker claim no sunny triple holds. Finite class enumeration is only n=3; includes non-sunny single-point lines.'})

# Reusable independent rational Euclidean geometry.
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def dot(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def norm(a):return dot(a,a)
def center(a,b,c):
 u=mul(sub(b,a),2);v=mul(sub(c,a),2);r=norm(b)-norm(a);s=norm(c)-norm(a);det=u[0]*v[1]-u[1]*v[0];assert det
 o=((r*v[1]-u[1]*s)/det,(u[0]*s-r*v[0])/det)
 assert norm(sub(o,a))==norm(sub(o,b))==norm(sub(o,c));return o
geo=[]
for z,w in product([F(2),F(3),F(4),F(5)],[F(3,2),F(2),F(3),F(4)]):
 X=(z+1/z)/2;Y=(w*w-1)/(w*w+1);r=(X-Y)/2;big=(X+Y)/2;y=(z-1/z)*w/(2*(w*w+1));x=(1+r*r-big*big)/2
 A=(x,y);B=(x,-y);M=(F(0),F(0));N=(F(1),F(0));C=(-r,F(0));Dp=(1+big,F(0))
 assert r>0 and big>r and norm(A)==r*r and norm(sub(A,N))==big*big
 P=center(A,C,Dp);v=sub(P,A);E=add(A,mul(v,-2*dot(A,v)/norm(v)));Fp=add(A,mul(v,-2*dot(sub(A,N),v)/norm(v)))
 assert E!=A and Fp!=A and norm(E)==r*r and norm(sub(Fp,N))==big*big
 H=(P[0],P[0]*(1-P[0])/P[1]);assert dot(H,sub(P,N))==0 and dot(sub(H,N),P)==0
 O=center(B,E,Fp);normal=(-v[1],v[0]);residual=dot(sub(O,H),normal)**2-norm(sub(O,B))*norm(normal);assert residual==0
 T=1+X;U=1-Y*Y;K=X*X*Y**4+Y*Y*(T*U*(X-1)-1)
 assert Y*Y*U+K==(X*X-1)*Y*Y
 geo.append({'z':z,'w':w,'r':r,'R':big,'A':A,'P':P,'H':H,'circumcenter_BEF':O,'tangency_residual':residual})
done('IMO-P2',{'rational_configurations':geo,'scope':'16 rational configurations satisfy geometry and terminal polynomial identity; not universal proof certification. Original PDF p40/p41 resolves parentheses lost in text extraction.'})

def v2(n):
 assert n>0;return (n&-n).bit_length()-1
def bonza(n):return 1 if n%2 else 4 if n==2 else 2**(v2(n)+2)
assert all((pow(b,a,bonza(a))-pow(bonza(b),bonza(a),bonza(a)))%bonza(a)==0 for a,b in product(range(1,65),repeat=2))
done('IMO-P3',{'input_range':[1,64],'ordered_pairs':4096,'construction_satisfies_divisibility_on_range':True,'ratio_at4':F(bonza(4),4),'scope':'Finite check of supplied construction; does not prove Dirichlet theorem, LTE or global classification.'})

@cache
def divisors(n):
 out=set()
 for d in range(1,isqrt(n)+1):
  if n%d==0:out.add(d);out.add(n//d)
 out.discard(n);return tuple(sorted(out))
def admitted(n):
 if n%6:return False
 e=v2(n);f=0;m=n
 while m%3==0:m//=3;f+=1
 return e%2==1 and f>=(e+1)//2 and n%5!=0
orbits=[];lemmas=0
for n in range(1,2049):
 ds=divisors(n)
 if len(ds)>=3 and n%6:
  nxt=sum(ds[-3:]);assert nxt<n and nxt%6;lemmas+=1
 seen=set();cur=n;trajectory=[]
 while cur not in seen and len(divisors(cur))>=3:
  seen.add(cur);trajectory.append(cur);cur=sum(divisors(cur)[-3:]);assert len(trajectory)<256
 cycle=cur in seen;assert cycle==admitted(n)
 if cycle:assert cur==trajectory[-1]
 orbits.append({'n':n,'length':len(trajectory),'terminal':cur,'fixed':cycle})
done('IMO-P4',{'starts':2048,'lemma_inputs':lemmas,'all_match_classification':True,'max_orbit_length':max(x['length'] for x in orbits),'fixed_count':sum(x['fixed'] for x in orbits),'orbits':orbits,'scope':'Bounded integer comparison; printed general descent argument read separately.'})

# IMO P6: preserve geometry; exact minimum rectangle partitions for every small hole permutation.
def rect_partition(n,perm):
 hole={(r,perm[r]) for r in range(n)};cells=[(r,c) for r in range(n) for c in range(n) if (r,c) not in hole];idx={p:i for i,p in enumerate(cells)};rect=[]
 for r0 in range(n):
  for r1 in range(r0,n):
   for c0 in range(n):
    for c1 in range(c0,n):
     covered={(r,c) for r in range(r0,r1+1) for c in range(c0,c1+1)}
     if not covered&hole:rect.append((sum(1<<idx[p] for p in covered),(r0,r1,c0,c1)))
 bycell=[[i for i,(mask,box) in enumerate(rect) if mask>>j&1] for j in range(len(cells))]
 @cache
 def solve(mask):
  if not mask:return ()
  bit=(mask&-mask).bit_length()-1;best=None
  for i in bycell[bit]:
   rm=rect[i][0]
   if rm&mask==rm:
    rest=solve(mask^rm);ans=(i,)+rest
    if best is None or len(ans)<len(best):best=ans
  assert best is not None;return best
 answer=[rect[i][1] for i in solve((1<<len(cells))-1)];covered=set()
 for r0,r1,c0,c1 in answer:
  cs={(r,c) for r in range(r0,r1+1) for c in range(c0,c1+1)};assert not cs&covered and not cs&hole;covered|=cs
 assert covered==set(cells)
 return {'n':n,'hole_columns':perm,'minimum':len(answer),'rectangles_zero_based_inclusive':answer,'dp_states':solve.cache_info().currsize}
partitions=[rect_partition(n,p) for n in [2,3,4] for p in permutations(range(n))]
counter=next(x for x in partitions if x['minimum']<2*x['n']-2)
for x in partitions:
 if list(x['hole_columns'])==list(range(x['n'])):assert x['minimum']==2*x['n']-2
done('IMO-P6',{'small_boards':len(partitions),'partitions':partitions,'counterexample_to_generalized_bound':counter,'row_permutation_example':{'original_rectangle':[[0,0],[1,0]],'row_map':[0,2,1],'mapped_cells':[[0,0],[2,0]],'remains_rectangle':False},'scope':'Refutes arbitrary row renaming and generalized 2n−2 bound on a small board; does not solve n=2025.'})

def floor(x):return x.numerator//x.denominator
def floor_value(n,t):return F(floor(n*t))-sum((F(floor(k*t),k) for k in range(1,n+1)),F(0))
floors=[]
for n in range(2,17):
 breaks=sorted({F(j,k) for k in range(1,n+1) for j in range(k+1)});maxval=sum((F(1,k) for k in range(1,n+1)),F(0))-1;tests=0
 for l,r in zip(breaks,breaks[1:]):
  for t in [l,(l+r)/2]:
   val=floor_value(n,t);assert val<=maxval and ((val==maxval)==(t>=F(n-1,n)))
   for shift in [-2,-1,1,2]:assert floor_value(n,t+shift)==val
   tests+=1
 floors.append({'n':n,'piecewise_intervals':len(breaks)-1,'tested_points':tests,'maximum':maxval,'max_interval':[F(n-1,n),F(1)]})
done('USAMO-P1',{'cases':floors,'scope':'Every floor-function cell for n2–16; maximum left endpoint included and right1 excluded; integer shifts also checked.'})

@cache
def greedy_worst(row):
 if len(row)==1:return row[0],()
 threshold=min(max(row[i:i+2]) for i in range(len(row)-1));best=(-1,())
 for i in range(len(row)-1):
  if max(row[i:i+2])==threshold:
   nxt=row[:i]+(threshold+1,)+row[i+2:];value,trail=greedy_worst(nxt)
   if value>best[0]:best=(value,(i,)+trail)
 return best
greedy_rows=0;failures=[]
for n in range(1,7):
 for row in product(range(4),repeat=n):
  S=sum(2**x for x in row);final,trail=greedy_worst(row);greedy_rows+=1
  if 2**final>=4*S:failures.append({'exponents':row,'sum':S,'final':2**final,'merge_indices':trail})
done('USAMO-P2',{'rows':greedy_rows,'all_tie_choices_explored':True,'cache_states':greedy_worst.cache_info().currsize,'algorithm_counterexamples':failures,'counterexample_count':len(failures),'printed_inference_countermodel':{'X':3,'L':2,'U':4,'X_gt_L':3>2,'L_le_U':2<=4,'X_gt_U':3>4},'scope':'p59 infers X>U from X>L and L<=U, which is invalid. Bounded algorithm search does not itself prove all rows succeed.'})

def circle_param(t):return ((1-t*t)/(1+t*t),2*t/(1+t*t))
geo3=[]
for tparam,aparam in product([F(1,4),F(1,3),F(1,2),F(2,3)],[F(1,10),F(1,5),F(1,4),F(1,3),F(1,2)]):
 t,s=circle_param(tparam);a,b=circle_param(aparam);A=(a,b);B=(-t,-s);C=(-t,s)
 sides=[norm(sub(A,B)),norm(sub(A,C)),norm(sub(B,C))]
 if len(set(sides))<3:continue
 angles=[(sub(y,x),sub(z,x)) for x,y,z in [(A,B,C),(B,A,C),(C,A,B)]]
 if any(dot(u,v)<=0 or 4*dot(u,v)**2==norm(u)*norm(v) for u,v in angles):continue
 Q=t*t-s*s;C1=a*t+b*s;C2=a*t-b*s;M=Q+F(1,2);L=a+4*t**3-3*t
 if not L or not Q+C1 or not Q+C2:continue
 u=(C1-F(1,2))/(Q+C1);v=(C2-F(1,2))/(Q+C2);Yp=add(A,mul(sub(C,A),u));Zp=add(A,mul(sub(B,A),v))
 assert dot(Yp,(t,s))==F(1,2) and dot(Zp,(t,-s))==F(1,2)
 O=center(A,Yp,Zp);claimed=(-M*(1-2*a*t)/L,2*M*b*t/L);assert O==claimed
 I=(-1/(2*(1+t)),F(0));ri=I[0]+1;rsq=norm(sub(O,A));dsq=norm(sub(O,I));residual=(dsq-rsq-ri*ri)**2-4*rsq*ri*ri;assert residual==0 and dsq>0
 printed=C1+u*(Q-C1)-F(1,2);correct=C1+u*(-Q-C1)-F(1,2);assert correct==0
 geo3.append({'theta_param':tparam,'alpha_param':aparam,'A':A,'B':B,'C':C,'circumcenter':O,'incenter':I,'tangency_polynomial_residual':residual,'printed_p60_linear_equation_residual':printed,'corrected_equation_residual':correct})
assert geo3 and any(x['printed_p60_linear_equation_residual']!=0 for x in geo3)
done('USAMO-P3',{'rational_configurations':geo3,'scope':'Acute scalene non60 configurations explicitly filtered; geometric tangency checked exactly. p60 displayed intermediate sign is wrong while following u formula matches direct geometry. No full regrade.'})

digits=[0,2,3,4,5,6,7,8,9];trans={(c,d):{(a+b+c)//10 for a,b in product(digits,repeat=2) if (a+b+c)%10==d} for c,d in product([0,1],range(10))}
def automaton(number,L):
 states={0}
 for d in reversed(str(number).zfill(L)):states=set().union(*(trans[c,int(d)] for c in states))
 return 0 not in states
limit=10000;free=[x for x in range(limit) if '1' not in str(x)];bits=sum(1<<x for x in free);sums=0
for a in free:sums|=bits<<a
counts=[]
for L in range(1,5):
 bad=[]
 for n in range(10**L):
  bysum=not bool(sums>>n&1);bynfa=automaton(n,L);assert bysum==bynfa
  if bysum:bad.append(n)
 assert len(bad)==2**L-1;counts.append({'digits':L,'checked_numbers':10**L,'solitary_count':len(bad),'solitary_numbers':bad})
done('USAMO-P4',{'digit_transitions':{str(k):sorted(v) for k,v in trans.items()},'exhaustive_counts':counts,'independent_methods':'Exact sumset of all1-free integers below10000 vs digit carry NFA; no floating point.'})

maxab=128;phi=list(range(maxab*maxab+2))
for p in range(2,len(phi)):
 if phi[p]==p:
  for n in range(p,len(phi),p):phi[n]-=phi[n]//p
fib=[1,1]
while fib[-1]<maxab:fib.append(fib[-1]+fib[-2])
solutions=[]
for a,b in product(range(1,maxab+1),repeat=2):
 if (a*a+b*b+1)%phi[a*b+1]==0:
  assert a in fib and b in fib;solutions.append([a,b])
mod9=[(a,b,(a*a+b*b+1)%9) for a,b in product(range(9),repeat=2) if a*b%9==8];assert len(mod9)==6 and all(x[2]==3 for x in mod9)
pair=(1,2);descent=[]
fib_sequence=[0,1]
while len(fib_sequence)<27:fib_sequence.append(fib_sequence[-1]+fib_sequence[-2])
for i in range(12):
 a,b=pair;assert (b*b+1)%a==0 and pair==(fib_sequence[2*i+1],fib_sequence[2*i+3])
 descent.append(pair);pair=(b,(b*b+1)//a)
done('USAMO-P6',{'ordered_pairs_checked':maxab*maxab,'range':[1,maxab],'solutions':solutions,'mod9_pairs':mod9,'inverse_descent_pairs':descent,'scope':'Bounded totient criterion, residue table and integer recurrence; not a machine proof of all positive integers.'})

result={'passed':True,'seconds':time.time()-start,'scope':'Full appendix text read separately. These are exact bounded checks for 10 of12 problems; IMO-P5 andUSAMO-P5 have reading notes only. No contest score re-evaluation, API, neural model ortraining.','groups':groups}
(D/'output-claims-check-v2.json').write_text(json.dumps(encode(result),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'groups':len(groups),'seconds':result['seconds'],'greedy_counterexamples':len(failures),'small_grid_counterexample':encode(counter),'geometry_counts':[len(geo),len(geo3)]}),flush=True)
