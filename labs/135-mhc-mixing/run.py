"""Original CPU matrix study: exact double stochasticity, finite normalization and routing Jacobians."""
from __future__ import annotations
import argparse, hashlib, itertools, json, math, platform, sys, time
from fractions import Fraction as F
from pathlib import Path

def shape(a):
    if not a or any(len(row)!=len(a) for row in a):
        raise ValueError("a nonempty square matrix is required")
    if any(not math.isfinite(float(v)) for row in a for v in row):
        raise ValueError("matrix entries must be finite")
    return len(a)

def mv(a,x):
    return [sum((v*y for v,y in zip(row,x)),F(0)) for row in a]

def mm(a,b):
    return [[sum((a[i][k]*b[k][j] for k in range(len(a))),F(0))
             for j in range(len(a))] for i in range(len(a))]

def stochastic(a):
    n=shape(a)
    return (all(x>=0 for row in a for x in row) and
            all(sum(row)==1 for row in a) and
            all(sum(a[i][j] for i in range(n))==1 for j in range(n)))

def normalize(a,axis,eps):
    n=len(a)
    sums=[sum(a[i][j] for j in range(n)) if axis==1 else sum(a[j][i] for j in range(n)) for i in range(n)]
    return [[a[i][j]/(sums[i if axis==1 else j]+eps) for j in range(n)] for i in range(n)]

def sinkhorn(logits,steps,order,eps=0.0):
    shape(logits)
    if type(steps) is not int or steps<1 or not math.isfinite(eps) or eps<0:
        raise ValueError("positive integer steps and finite nonnegative epsilon required")
    if order=="exp_column_row":
        m=max(x for row in logits for x in row)
        a=[[math.exp(x-m) for x in row] for row in logits]
        for _ in range(steps):
            a=normalize(normalize(a,0,eps),1,eps)
    elif order=="rowsoftmax_column":
        a=[]
        for row in logits:
            z=[math.exp(x-max(row)) for x in row];s=sum(z);a.append([x/s+eps for x in z])
        a=normalize(a,0,eps)
        for _ in range(steps-1):
            a=normalize(normalize(a,1,eps),0,eps)
    else:raise ValueError("unknown normalization order")
    return a

def residual(a):
    n=len(a)
    return {"row_error":max(abs(sum(row)-1) for row in a),
            "column_error":max(abs(sum(a[i][j] for i in range(n))-1) for j in range(n))}

def norm2_2x2(a):
    x,y=a[0];z,w=a[1];p=x*x+z*z;q=y*y+w*w;r=x*y+z*w
    return math.sqrt((p+q+math.sqrt((p-q)**2+4*r*r))/2)

def dynamic(x,k=10.):
    d=x[0]-x[1];p=1/(1+math.exp(-k*(d-1)))
    return [p*x[0]+(1-p)*x[1],(1-p)*x[0]+p*x[1]]

def pack(x):
    if isinstance(x,F):return {"fraction":str(x),"decimal":float(x)}
    if isinstance(x,dict):return {k:pack(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [pack(v) for v in x]
    return x

def run():
    n=4;perms=list(itertools.permutations(range(n)))
    mats=[[[F(i==j) for j in range(n)] for i in range(n)],
          [[F(1,n) for _ in range(n)] for _ in range(n)],
          [[F(j==(i+1)%n) for j in range(n)] for i in range(n)]]
    for seed in range(11):
        weights=[(i+1)*(seed+3)%17+1 for i in range(len(perms))];total=sum(weights)
        mats.append([[sum((F(w,total) for w,p in zip(weights,perms) if p[i]==j),F(0))
                      for j in range(n)] for i in range(n)])
    checks=0;exact=[]
    for index,a in enumerate(mats):
        assert stochastic(a)
        for raw in itertools.product([-1,0,1],repeat=n):
            x=list(map(F,raw));y=mv(a,x)
            assert sum(y)==sum(x) and all(min(x)<=v<=max(x) for v in y)
            assert sum(v*v for v in y)<=sum(v*v for v in x)
            checks+=1
        exact.append({"matrix_index":index,"matrix":a})
    closure=0
    for a,b in itertools.product(mats,repeat=2):
        assert stochastic(mm(a,b));closure+=1
    assert checks==1134 and closure==196
    collapse=mv(mats[1],[F(1),F(-1),F(0),F(0)]);assert collapse==[F(0)]*4
    logits_cases=[[[0.,0.],[0.,-20.]],[[4.,-4.],[-4.,4.]],[[0.,2.],[3.,-1.]],
                  [[10. if i==j else -10. for j in range(4)] for i in range(4)],
                  [[12. if j==0 else float(i==j) for j in range(4)] for i in range(4)]]
    floats=[]
    for case_id,steps,order,eps in itertools.product(range(5),[1,2,5,20,100],
                                                      ["exp_column_row","rowsoftmax_column"],[0.,1e-6]):
        a=sinkhorn(logits_cases[case_id],steps,order,eps)
        row={"case":case_id,"steps":steps,"order":order,"epsilon":eps,"matrix":a,**residual(a)}
        if len(a)==2:row["spectral_norm"]=norm2_2x2(a)
        floats.append(row)
    assert len(floats)==100
    witness=next(x for x in floats if x["case"]==0 and x["steps"]==20 and x["order"]=="exp_column_row" and x["epsilon"]==0)
    assert witness["column_error"]>1e-4 and witness["spectral_norm"]>1.
    # Same-point fixed matrix has norm 1; dependence on input adds a Jacobian term.
    x=[1.,0.];h=1e-6;jac=[[0.,0.],[0.,0.]]
    for j in range(2):
        xp=x.copy();xm=x.copy();xp[j]+=h;xm[j]-=h
        yp,ym=dynamic(xp),dynamic(xm)
        for i in range(2):jac[i][j]=(yp[i]-ym[i])/(2*h)
    expected=[[3.,-2.],[-2.,3.]]
    assert max(abs(jac[i][j]-expected[i][j]) for i in range(2) for j in range(2))<1e-8
    assert dynamic(x)==[.5,.5] and abs(norm2_2x2(jac)-5)<1e-8
    uniform2=[[.5,.5],[.5,.5]];assert norm2_2x2(uniform2)==1
    memory=[]
    for width,layers in itertools.product([1,2,4,8],[8,12,30,60]):
        candidates=[(k,width*math.ceil(layers/k)+(width+2)*k) for k in range(1,layers+1)]
        best=min(v for k,v in candidates)
        memory.append({"streams":width,"residual_layers":layers,"continuous_optimum":math.sqrt(width*layers/(width+2)),
                       "discrete_optima":[k for k,v in candidates if v==best],"minimum_variable_units_per_C":best})
    stages=[10]*6;width=4
    staged=[{"block_size":k,"variable_units_per_C":width*sum(math.ceil(s/k) for s in stages)+(width+2)*k} for k in range(1,11)]
    assert min(staged,key=lambda r:r["variable_units_per_C"])["block_size"]==5
    unconstrained=[{"depth":d,"gain":F(11,10)**d} for d in [1,4,16,64]]
    invalid=0
    for args in [([],1,"exp_column_row",0.),([[0.,0.]],1,"exp_column_row",0.),
                 ([[float("nan")]],1,"exp_column_row",0.),([[0.]],0,"exp_column_row",0.),
                 ([[0.]],1,"unknown",0.),([[0.]],1,"exp_column_row",-1.)]:
        try:sinkhorn(*args)
        except ValueError:invalid+=1
        else:raise AssertionError("invalid input accepted")
    assert invalid==6
    return pack({"scope":"original exact and floating-point matrix calculations; not model training or speed benchmarks",
      "exact_matrices":exact,"vector_contraction_checks":checks,"product_closure_checks":closure,"mean_preserving_information_loss_example":collapse,
      "finite_normalization_cases":floats,"finite_20_iteration_counterexample":witness,
      "input_dependent_example":{"x":x,"output":dynamic(x),"fixed_matrix":uniform2,"fixed_matrix_spectral_norm":1.,
                                  "analytic_jacobian":expected,"finite_difference_jacobian":jac,"jacobian_spectral_norm":norm2_2x2(jac),"FD_components":4},
      "memory_enumeration":memory,"pipeline_stages":stages,"stage_constrained_memory":staged,
      "unconstrained_gain":unconstrained,"IO_example_n4_C2560":{"residual_maintenance_elements":3*2560,
        "unfused_HC_maintenance_elements":34*2560+48,"excludes_layer_function_and_parameter_traffic":True},
      "invalid_input_rejections":invalid,"model_calls":0,"backward_calls":0,"optimizer_steps":0,"GPU_calls":0})

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--out",type=Path,required=True);args=parser.parse_args()
    if not __debug__:parser.error("do not use -O; exact checks are required")
    out=args.out.resolve()
    if out.exists():parser.error("output directory must not already exist")
    start=time.perf_counter();result=run();data=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
    out.mkdir(parents=True,exist_ok=False);(out/"results.json").write_bytes(data)
    provenance={"python":platform.python_version(),"platform":platform.platform(),"script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      "results_sha256":hashlib.sha256(data).hexdigest(),"elapsed_seconds":time.perf_counter()-start,"command":sys.argv,"third_party_dependencies":[]}
    (out/"provenance.json").write_bytes((json.dumps(provenance,ensure_ascii=False,indent=2)+"\n").encode())
    print(json.dumps({"vector_checks":1134,"closure_checks":196,"finite_cases":100,"results_sha256":provenance["results_sha256"],
                      "finite20_column_error":result["finite_20_iteration_counterexample"]["column_error"],
                      "dynamic_jacobian_norm":result["input_dependent_example"]["jacobian_spectral_norm"]}))
if __name__=="__main__":main()
