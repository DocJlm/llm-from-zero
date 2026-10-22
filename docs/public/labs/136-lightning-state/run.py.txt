"""Original exact-arithmetic teaching checks; no upstream imports or model execution."""
from fractions import Fraction as F
from pathlib import Path
import argparse,hashlib,json,math,random,sys,time

def zero(d,e):return [[F(0) for _ in range(e)] for _ in range(d)]
def outer(k,v):return [[a*b for b in v] for a in k]
def add(a,b):return [[x+y for x,y in zip(u,v)] for u,v in zip(a,b)]
def scale(a,s):return [[x*s for x in row] for row in a]
def project(q,s):return [sum(q[j]*s[j][k] for j in range(len(q))) for k in range(len(s[0]))]
def validate(q,k,v,r):
    if not isinstance(r,F) or not F(0)<r<=1:raise ValueError("decay must be Fraction in (0,1]")
    if not q or len(q)!=len(k) or len(k)!=len(v):raise ValueError("equal nonempty sequence lengths required")
    d,e=len(q[0]),len(v[0])
    if not d or not e:raise ValueError("positive key and value dimensions required")
    if any(len(x)!=d for x in q+k) or any(len(x)!=e for x in v):raise ValueError("ragged or mismatched vectors")
    if any(not isinstance(x,F) for row in q+k+v for x in row):raise ValueError("Fraction values required")
    return d,e

def direct(q,k,v,r):
    d,e=validate(q,k,v,r)
    return [[sum(r**(t-s)*sum(q[t][j]*k[s][j] for j in range(d))*v[s][a] for s in range(t+1)) for a in range(e)] for t in range(len(q))]

def recurrent(q,k,v,r,initial=None):
    d,e=validate(q,k,v,r)
    if initial is not None:
        if not isinstance(initial,list) or len(initial)!=d or any(not isinstance(row,list) or len(row)!=e for row in initial):
            raise ValueError("initial state must match key_dim x value_dim")
        if any(not isinstance(x,F) for row in initial for x in row):raise ValueError("initial state requires Fraction values")
    state=zero(d,e) if initial is None else [row[:] for row in initial];out=[];states=[]
    for qi,ki,vi in zip(q,k,v):
        state=add(scale(state,r),outer(ki,vi));out.append(project(qi,state));states.append(state)
    return out,state,states

def block(q,k,v,r,b):
    d,e=validate(q,k,v,r)
    if not isinstance(b,int) or isinstance(b,bool) or b<1:raise ValueError("positive integer block size required")
    carry=zero(d,e);out=[]
    for start in range(0,len(q),b):
        end=min(start+b,len(q));m=end-start
        for t in range(start,end):
            old=project(q[t],scale(carry,r**(t-start+1)))
            within=[sum(r**(t-s)*sum(q[t][j]*k[s][j] for j in range(d))*v[s][a] for s in range(start,t+1)) for a in range(e)]
            out.append([x+y for x,y in zip(old,within)])
        summary=zero(d,e)
        for i in range(start,end):summary=add(summary,scale(outer(k[i],v[i]),r**(end-1-i)))
        carry=add(scale(carry,r**m),summary)
    return out,carry

def compose(first,second):
    a,s=first;b,t=second
    return b*a,add(scale(s,b),t)

def tree_reduce(parts):
    if len(parts)==1:return parts[0]
    middle=len(parts)//2
    return compose(tree_reduce(parts[:middle]),tree_reduce(parts[middle:]))

def encode(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,(list,tuple)):return [encode(y) for y in x]
    if isinstance(x,dict):return {k:encode(v) for k,v in x.items()}
    return x

def run():
    rng=random.Random(13601);rows=[];checks={'datasets':0,'block_comparisons':0,'query_outputs':0,'prefix_resume_splits':0,'future_perturbations':0,'tree_summaries':0}
    for n in [1,2,3,7,8,9,15,16,17]:
        for d,e in [(1,1),(2,3),(3,2)]:
            for r in [F(1),F(1,2),F(3,4)]:
                for trial in range(3):
                    def values(width):return [[F(rng.randint(-3,3),rng.choice([1,2])) for _ in range(width)] for _ in range(n)]
                    q,k,v=values(d),values(d),values(e)
                    expected=direct(q,k,v,r);actual,state,states=recurrent(q,k,v,r)
                    assert actual==expected
                    for b in [1,2,4,8]:
                        got,final=block(q,k,v,r,b);assert got==expected and final==state
                        checks['block_comparisons']+=1
                        summaries=[]
                        for start in range(0,n,b):
                            end=min(start+b,n)
                            _,local,_=recurrent(q[start:end],k[start:end],v[start:end],r)
                            summaries.append((r**(end-start),local))
                        a,s=tree_reduce(summaries);assert a==r**n and s==state
                        checks['tree_summaries']+=1
                    for split in range(1,n):
                        prefix,past,_=recurrent(q[:split],k[:split],v[:split],r)
                        suffix,end,_=recurrent(q[split:],k[split:],v[split:],r,initial=past)
                        assert prefix+suffix==expected and end==state
                        checks['prefix_resume_splits']+=1
                    if n>1:
                        boundary=n//2;changed=[row[:] for row in v]
                        for i in range(boundary,n):changed[i]=[x+100 for x in changed[i]]
                        assert direct(q,k,changed,r)[:boundary]==expected[:boundary]
                        checks['future_perturbations']+=1
                    rows.append({'id':len(rows),'length':n,'key_dim':d,'value_dim':e,'decay':r,'trial':trial,'q':q,'k':k,'v':v,'outputs':expected,'final_state':state})
                    checks['datasets']+=1;checks['query_outputs']+=n
    # Hand-calculable decayed carry; the last single-token block must use the previous block's state.
    q=[[F(1)],[F(1)],[F(2)]];k=[[F(1)],[F(2)],[F(1)]];v=[[F(2)],[F(1)],[F(3)]]
    y,s,states=recurrent(q,k,v,F(1,2));assert y==[[F(2)],[F(3)],[F(9)]]
    premature=F(2)*F(1,2)*s[0][0]+F(2)*F(1)*F(3);assert premature==F(21,2) and premature!=y[-1][0]
    # Two histories share a linear state, while attention to stored keys/values can distinguish them.
    ck=[[F(1)],[F(-1)]];cq=[[F(1)],[F(1)]];va=[[F(1)],[F(1)]];vb=[[F(0)],[F(0)]]
    _,sa,_=recurrent(cq,ck,va,F(1));_,sb,_=recurrent(cq,ck,vb,F(1));assert sa==sb==[[F(0)]]
    soft_a=sum(math.exp(float(x[0]))*float(vv[0]) for x,vv in zip(ck,va))/sum(math.exp(float(x[0])) for x in ck)
    soft_b=sum(math.exp(float(x[0]))*float(vv[0]) for x,vv in zip(ck,vb))/sum(math.exp(float(x[0])) for x in ck)
    assert soft_a==1 and soft_b==0
    # Packing without resetting the state changes the next independent sample.
    _,carry,_=recurrent([[F(1)]],[[F(1)]],[[F(2)]],F(1,2))
    independent,_,_=recurrent([[F(1)]],[[F(1)]],[[F(3)]],F(1,2))
    leaked,_,_=recurrent([[F(1)]],[[F(1)]],[[F(3)]],F(1,2),initial=carry)
    assert independent==[[F(3)]] and leaked==[[F(4)]]
    contracts=[]
    base=([[F(1)]],[[F(1)]],[[F(1)]],F(1))
    for name,args in [('zero_decay',(*base[:3],F(0))),('large_decay',(*base[:3],F(2))),('float_decay',(*base[:3],0.5)),
        ('empty',([],[],[],F(1))),('length_mismatch',([[F(1)]],[[F(1)],[F(1)]],[[F(1)]],F(1))),
        ('ragged',([[F(1),F(2)]],[[F(1)]],[[F(1)]],F(1))),('float_value',([[1.0]],[[F(1)]],[[F(1)]],F(1)))]:
        try:direct(*args)
        except ValueError as ex:contracts.append({'name':name,'error':str(ex)})
        else:raise AssertionError(name)
    for b in [0,-1,True,1.5]:
        try:block(*base,b)
        except ValueError as ex:contracts.append({'name':'block_'+str(b),'error':str(ex)})
        else:raise AssertionError(b)
    for name,initial in [('state_rows',[]),('state_columns',[[]]),('state_float',[[1.0]])]:
        try:recurrent(*base,initial=initial)
        except ValueError as ex:contracts.append({'name':name,'error':str(ex)})
        else:raise AssertionError(name)
    return encode({'scope':'Original exact Q/K/V arithmetic, not a trained model, GPU kernel benchmark or MiniMax score reproduction.',
      'seed':13601,'checks':checks,'datasets':rows,'hand_example':{'outputs':y,'states':states,'premature_final_block_output':premature},
      'collision':{'keys':ck,'values_a':va,'values_b':vb,'linear_state_a':sa,'linear_state_b':sb,'softmax_a':soft_a,'softmax_b':soft_b},
      'packed_reset':{'independent':independent,'unreset':leaked},'contract_rejections':contracts})

if __name__=='__main__':
    if not __debug__:raise SystemExit("Do not use -O: these checks require assertions.")
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args()
    target=Path(args.out)
    if target.exists():raise SystemExit("Output already exists; no overwrite.")
    started=time.perf_counter();data=run()
    payload=(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode();target.mkdir(parents=True)
    (target/'results.json').write_bytes(payload)
    provenance={'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'results_sha256':hashlib.sha256(payload).hexdigest(),
      'python':sys.version,'elapsed_seconds':time.perf_counter()-started,'new_training_steps':0,'model_calls':0,'upstream_code_executed':False,'GPU_calls':0}
    (target/'provenance.json').write_bytes((json.dumps(provenance,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'checks':data['checks'],'contract_rejections':len(data['contract_rejections']),'results_sha256':provenance['results_sha256']}))
