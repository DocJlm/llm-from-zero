"""Independent arithmetic/protocol/state-machine preflight; no Lab150 neural runtime."""
from pathlib import Path
import json,itertools,collections,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
checks=[]
def check(name,ok,**detail):
    assert ok,(name,detail);checks.append({'name':name,**detail})
worlds={'train':320,'validation':64,'test':128};controls={'train':8,'validation':4,'test':4}
images={s:n*6*(2 if s=='test' else 1)+controls[s] for s,n in worlds.items()}
records={s:n*2 for s,n in images.items()}
check('world_counts',sum(worlds.values())==512)
check('image_and_mode_counts',sum(images.values())==3856 and records=={'train':3856,'validation':776,'test':3080},images=images,records=records)
check('raw_pixel_bytes',sum(images.values())*160*48==29614080,bytes=29614080,PNG_measured=False)
for gap,width in [(1,37),(2,41)]:
    actual=6*5+4*gap+3
    check('style_width_'+str(gap),actual==width and 3+actual<48,width=actual)
check('glyph_vertical_fit',4+7<16)
for weights in [[.7,.1,.1,.1],[.45,.125,.125,.1,.1,.1]]:
    check('mixture_sum_'+str(len(weights)),abs(sum(weights)-1)<1e-12)
check('control_mixture',1/16+15/16==1)
grid=[(r,c) for r in range(2) for c in range(3)]
cell_kinds=[('BETA','07'),(None,None),('?',None)]
lengths={'READ':set(),'CELLS':set()};combos=0
for kinds in itertools.product(cell_kinds,repeat=6):
    obj=[[r,c,*value] for (r,c),value in zip(grid,kinds)]
    cells=json.dumps(obj,separators=(',',':'),ensure_ascii=True)
    read='|'.join('_' if a is None else '?' if a=='?' else a+' '+q for a,q in kinds)
    assert json.loads(cells)==obj
    for mode,s in [('READ',read),('CELLS',cells)]:
        assert all(32<=ord(c)<=126 for c in s)
        assert all(8<=ord(c)+8<136 for c in s)
        lengths[mode].add(len(s)+1) # EOS counts
    combos+=1
check('cell_kind_protocol_templates',combos==3**6,combinations=combos,max_target_tokens={k:max(v) for k,v in lengths.items()},scope='All normal/blank/occluded kind combinations, fixed four-letter and two-digit lengths; not actual data generation')
check('output_budget',max(max(v) for v in lengths.values())<=256)
instruction='Copy visible cells.';fixed=4+len(instruction) # BOS USER mode ASSISTANT
features={2:(12//2)*(40//2+1)+2,1:12*(40+1)+2}
check('feature_counts',features=={2:128,1:494},features=features)
check('default_budget',features[2]+fixed+256<=512,prompt=features[2]+fixed,max_with_budget=features[2]+fixed+256)
check('ablation_budget',features[1]+fixed+256<=1024 and features[1]+fixed+256>512,prompt=features[1]+fixed,max_with_budget=features[1]+fixed+256)
check('max_real_target_in_ablation',features[1]+fixed+max(lengths['CELLS'])<=1024)
check('paired_rope_dimensions',sum([2]*4)==16//2)
check('KV_conditional_bytes',1*512*4*2*2*16*4==524288,FP32_B1_T512_bytes=524288,peak_memory=False)
# Discrete uniform quadrants form an exact finite probability space. This is an
# independent scalar oracle, not the future torch model/cache/checkpoint engine.
def choose(prefix,u):
    threshold=1 if sum(prefix)%2==0 else 3
    return 0 if u<threshold else 1
def ar(us):
    p=[]
    for u in us:p.append(choose(p,u))
    return p
def snap(p,us):
    n=len(p)
    return {'committed':p[:],'pending':None if n==len(us) else choose(p,us[n]),'uniforms_through_pending':list(us[:min(n+1,len(us))])}
def spec(us,stop=None,state=None):
    p=[] if state is None else state['committed'][:]
    if state is not None:assert state==snap(p,us)
    limit=len(us) if stop is None else stop
    assert len(p)<=limit<=len(us)
    while len(p)<limit:
        anchor=choose(p,us[len(p)])
        draft=[(sum(p)+j)%2 for j in range(3)]
        hypothesis=p+[anchor]+draft
        n=len(p)
        verified=[choose(hypothesis[:n+1+j],us[n+1+j]) for j in range(min(3,len(us)-n-1))]
        p.append(anchor)
        for j,value in enumerate(verified):
            if len(p)==limit or draft[j]!=value:break
            p.append(value)
    return snap(p,us)
hist_ar=collections.Counter();hist_spec=collections.Counter()
for us in itertools.product(range(4),repeat=3):
    a=ar(us);b=spec(us)['committed'];assert a==b
    hist_ar[tuple(a)]+=1;hist_spec[tuple(b)]+=1
check('exact_discrete_three_position_tree',hist_ar==hist_spec and sum(hist_spec.values())==64,uniform_paths=64,output_histogram={''.join(map(str,k)):v for k,v in sorted(hist_ar.items())},general_distribution_proof='Prefix coupling argument in design; finite fixture alone is not a universal proof')
resume_count=0
for short in itertools.product(range(4),repeat=3):
    us=(short*3)[:8];expected=ar(us)
    for stop in [0,1,7]:
        state=spec(us,stop=stop);result=spec(us,state=state)
        assert result==snap(expected,us);resume_count+=1
check('scalar_pending_resume',resume_count==192,resumes=resume_count,pause_points=[0,1,7],real_KV_or_neural_checkpoint=False)
result={'passed':True,'checks_count':len(checks),'checks':checks,'design':{'path':(D/'experiment-design.md').relative_to(R).as_posix(),'sha256':hashlib.sha256((D/'experiment-design.md').read_bytes()).hexdigest()},'Lab150_implemented':False,'neural_calls':0,'autograd_calls':0,'optimizer_updates':0,'scope':'Design preflight only: count/layout/byte budget and independent finite scalar selection/resume examples; no pixels, model, tensors or training generated'}
with (D/'design-preflight-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(checks),'protocol_templates':combos,'tree_paths':64,'scalar_resumes':resume_count})
