"""Source-bound author arithmetic. Does not import or execute upstream modules."""
from pathlib import Path
from fractions import Fraction as F
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'research/video-timesformer-source-arithmetic-v1.json'


def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists() or not __debug__:
        raise SystemExit('Preserve existing evidence and keep assertions enabled.')
    manifest_path=ROOT/'research/manifests/multimodal-video-timesformer-code-v1.json'
    manifest=json.loads(manifest_path.read_bytes())
    assert manifest['complete'] and manifest['commit']=='a5ef29a7b7264baff199a30b3306ac27de901133'
    for x in manifest['metadata']+manifest['files']:
        a=identity(ROOT/x['path'])
        assert a['bytes']==x['bytes'] and a['sha256']==x['sha256'],x['path']
    sources={x['upstream_path']:(ROOT/x['path']).read_bytes().decode('utf8') for x in manifest['files']}
    checks=[]

    def check(name,actual,expected,scope):
        checks.append({'id':name,'actual':actual,'expected':expected,'passed':actual==expected,'scope':scope})

    B,T,H,W,P,D=2,4,32,48,16,8
    N=(H//P)*(W//P)
    check('S5-01-shapes',[N,3*P*P,[B*T,N,D],[B*N,T,D],[B,N*T+1,D]],[6,768,[8,6,8],[12,4,8],[2,25,8]],'Authored small tensor dimensions, not a model forward')
    frame_order=[100*b+10*n+t for b in range(B) for t in range(T) for n in range(N)]
    time_groups=[[frame_order[(b*T+t)*N+n] for t in range(T)] for b in range(B) for n in range(N)]
    check('S5-02-index-map',[time_groups[0],time_groups[1],time_groups[6]],[[0,1,2,3],[10,11,12,13],[100,101,102,103]],'Author-labelled indices; source rearrange expression motivates grouping, no einops execution')
    check('S5-03-invariant-mean',[str(sum(map(F,[1,4,9]))/3),str(sum(map(F,[9,4,1]))/3)],['14/3','14/3'],'Finite illustration; general permutation result follows commutativity under independent frame features')
    check('S5-04-joint-scores',(196*8+1)**2,2461761,'Per-video per-layer per-head score entries including CLS')
    check('S5-05-divided-scores',[196*8**2+8*(196+1)**2,6*4**2+4*(6+1)**2],[323016,292],'Temporal excludes CLS; spatial includes one CLS per frame')
    check('S5-06-query-conventions',[196+8+1,196+8+2],[205,206],'Public code visual-query count versus paper convention; neither is runtime')
    logits=[[8.,0.],[-3.,0.],[-3.,0.]]
    sums=[sum(row[k] for row in logits) for k in range(2)]
    probs=[]
    for row in logits:
        m=max(row);v=[math.exp(x-m) for x in row];probs.append([x/sum(v) for x in v])
    pA=sum(x[0] for x in probs)/3
    check('S5-07-aggregation-winners',[sums,max(range(2),key=lambda k:sums[k]),int(pA<.5)],[[2.,0.],0,1],'0=A,1=B; authored logits and two aggregation policies, no model predictions')
    check('S5-08-probability-rounding',[round(x[0],4) for x in probs]+[round(pA,4)],[.9997,.0474,.0474,.3648],'Floating-point author softmax calculation')
    target=int(re.search(r'^_C\.GLOBAL_BATCH_SIZE = (\d+)$',sources['timesformer/config/defaults.py'],re.M)[1])
    configs=[]
    for name in ['TimeSformer_divST_8x32_224.yaml','TimeSformer_divST_8x32_224_4gpus.yaml']:
        text=sources['configs/Kinetics/'+name]
        batch=int(re.search(r'^  BATCH_SIZE: (\d+)$',text,re.M)[1])
        gpus=int(re.search(r'^NUM_GPUS: (\d+)$',text,re.M)[1])
        shards=int(re.search(r'^NUM_SHARDS: (\d+)$',text,re.M)[1])
        configs.append([batch//gpus,target//(batch*shards)])
    check('S5-09-batch-fields',[target,configs],[64,[[1,8],[1,16]]],'Read exact YAML/default scalars; arithmetic only, no loader/DDP/training execution')
    check('S5-10-partial-window',[[i+1 for i in range(10) if (i+1)%8==0],10%8],[[8],2],'Symbolic full-window update schedule; not real gradients or an optimizer run')
    check('S5-11-nondivisible-target',[70//8,(70//8)*8],[8,64],'Floor-division consequence, not a 70-example update')
    delta=max(1000-256,0)
    check('S5-12-temporal-view',[str(F(delta*0,1)),str(F(delta*0,1)+255),str(F(delta,2)),str(F(delta,2)+255)],['0','255','372','627'],'Source formula with specified inputs versus authored center policy; no decode')
    check('S5-13-endpoint-grid',[int(F(255*i,7)) for i in range(8)],[0,36,72,109,145,182,218,255],'Exact rational endpoint grid with truncation; not Torch linspace or PyAV execution')
    passed=all(x['passed'] for x in checks)
    result={'scope':'Finite author source-based arithmetic for partial section5; not Lab C model acceptance',
            'source_manifest':identity(manifest_path),'source_assets_verified':24,'script':identity(Path(__file__)),
            'checks':checks,'probabilities':probs,'mean_probability_A':pA,
            'score_entry_ratio':2461761/323016,'passed':passed,'count':len(checks),
            'upstream_modules_imported_or_executed':False,'model_weights_loaded':False,
            'original_media_rerun':False}
    OUT.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'count':len(checks),'passed':passed,'mean_probability_A':pA,'receipt':identity(OUT)}))
    if not passed:raise SystemExit(1)


if __name__=='__main__':main()
