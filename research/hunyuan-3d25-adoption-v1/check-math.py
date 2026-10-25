"""Original small arithmetic/counterexample checks; not upstream model execution."""
from pathlib import Path
import json,math,hashlib,datetime
import numpy as np
D=Path(__file__).resolve().parent
rows=[]
def check(name,ok,observation):
    assert bool(ok),(name,observation)
    rows.append({'name':name,'passed':True,'observation':observation})
def rot(a):return np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
A=np.array([.75,.25]);va=np.array([.8,.2]);vm=np.array([.1,.9])
check('shared_attention_distinct_values',np.allclose([A@va,A@vm],[.65,.3]),[float(A@va),float(A@vm)])
rng=np.random.default_rng(391)
err=[]
for _ in range(100):
    q,k=rng.normal(size=(2,2));a,b=rng.uniform(-10,10,2)
    err.append(abs((rot(a)@q)@(rot(b)@k)-q@(rot(b-a)@k)))
check('relative_rotation_identity',max(err)<1e-12,{'cases':100,'max_error':max(err)})
q=np.array([1.,0.]);scores=[float(q@(rot(a)@q)) for a in [0,math.pi,2*math.pi]]
check('RoPE_not_monotonic_distance',scores[2]>scores[1],{'angles':[0,math.pi,2*math.pi],'scores':scores})
same=float(q@np.array([-1.,0.]));other=float(q@(rot(math.pi)@np.array([-2.,0.])))
check('same_position_not_maximum',other>same,{'same_position':same,'different_position':other})
u,g,c=rng.normal(size=(3,7));out=u+(g-u)+(c-g)
check('RomanTex_printed_Eq9_telescopes',np.allclose(out,c),{'max_error':float(np.max(abs(out-c))),'not_a_corrected_CFG_implementation':True})
pixel=(768/512)**2;pairs=pixel**2
check('resolution_cost_example',pixel==2.25 and pairs==5.0625,{'pixel_ratio':pixel,'full_pair_ratio':pairs,'not_runtime':True})
win,draw,loss=72.25,19.48,8.27
check('preference_share_interpretation',math.isclose(win+draw+loss,100) and 8.7<win/loss<8.8,{'win_lose_ratio':win/loss,'not_quality_multiplier':True})
decode=22.33/.491;generate=34.85/1.041
check('separate_FlashVDM_speed_ratios',45<decode<46 and 33<generate<34,{'decoding_author_table_ratio':decode,'generation_author_table_ratio':generate,'not_local_timing':True})
check('FlashVDM_1024_not_under_one_pp',93.60-91.90>1,{'1024_drop_percentage_points':93.60-91.90,'3072_drop_percentage_points':96.11-95.55})
bound=1/(1-.239)
check('sampling_only_Amdahl_bound',1.3<bound<1.32,{'ideal_speedup_if_sampling_free':bound,'assumed_author_baseline_fraction':.239})
groups=[set(range(i*1024,(i+1)*1024)) for i in range(3)]
check('local_KV_not_global_pruning',len(set.union(*groups))==3072,{'each_region':1024,'global_union':3072,'synthetic_counterexample':True})
check('star_and_ring_domain_bounds',.08+.22<.34 and .44+.12+.20+.055<1 and .12-.16-.035<0,
      {'max_star_coordinate':.30,'min_body_halfwidth':.34,'max_ring_x':.815,'ring_intersects_body_at_all_ranges':True})
def unit(v):return np.array(v,dtype=float)/np.linalg.norm(v)
def brdf(n,v,l,color,metal,rough):
    nv=float(n@v);nl=float(n@l)
    if nv<=0 or nl<=0 or np.linalg.norm(v+l)<=1e-8:return np.zeros(3)
    h=unit(v+l);nh=float(n@h);vh=float(np.clip(v@h,0,1));alpha=rough**2
    dist=alpha**2/(math.pi*(nh*nh*(alpha*alpha-1)+1)**2)
    def g(x):return 2*x/(x+math.sqrt(alpha*alpha+(1-alpha*alpha)*x*x))
    F0=.04*(1-metal)+color*metal;F=F0+(1-F0)*(1-vh)**5
    return (1-F)*(1-metal)*color/math.pi+F*dist*g(nv)*g(nl)/max(4*nv*nl,1e-8)
n=unit([0,0,1]);color=np.array([.2,.4,.6]);vals=[];sym=[]
for rough in [.08,.2,.5,.8,.92]:
    for metal in [0,.5,1]:
        for v,l in [(unit([0,0,1]),unit([1,1,1])),(unit([1,0,1e-5]),unit([-1,0,1e-5])),(unit([0,0,-1]),unit([0,0,1]))]:
            z=brdf(n,v,l,color,metal,rough);vals.extend(z);sym.append(float(np.max(abs(z-brdf(n,l,v,color,metal,rough)))))
check('BRDF_selected_cases_finite_nonnegative',np.isfinite(vals).all() and min(vals)>=0,{'cases':45,'max_component':max(vals),'no_energy_conservation_claim':True})
check('BRDF_selected_cases_reciprocal',max(sym)<1e-10,{'max_abs_difference':max(sym),'BRDF_not_cosine_weighted_radiance':True})
z=brdf(n,n,n,color,1,.5);expected=color/(4*math.pi*(.5**4))
check('BRDF_metal_normal_incidence',np.allclose(z,expected),{'actual':z.tolist(),'analytic':expected.tolist()})
result={'passed':True,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':rows,
 'counts':{'arithmetic_and_counterexample_checks':len(rows),'neural_forwards':0,'autograd_calls':0,'optimizer_updates':0,'full_training_runs':0},
 'scope':'NumPy FP64 original fixtures; no pretrained weights, upstream execution, meshes or generated media',
 'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
with (D/'math-checks.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(rows),'neural_forwards':0}))
