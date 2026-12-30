from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/video-time-evidence.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='8ee0c49bfea6373c0996ded759e012e6c87a1f79'
NAME='video-time-evidence'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==5152260 and len(names)==len(set(names))==340 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==44186153
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}


from collections import Counter
from copy import deepcopy
lab='labs/107-video-time-evidence/'
record='research/first-edition-review/part16-video-record/'
assets={k:v for k,v in sources.items() if k.startswith('docs/public/labs/video-selection/')}
assert len(assets)==7
for k,v in assets.items():assert sha(git(PIN,k))==v
def doc(k):return json.loads(files[k])
def result(k):return doc(lab+'results/'+k+'.json')
d=read(ROOT/'docs/.vitepress/theme/data/video-time-examples.json')
cpu=HERE/'part16-time-replay-20261230.json'
run107=read(cpu)
assert run107['driver']==digest(cpu.with_suffix('.py')) and run107['pin']==PIN and run107['archive']==archive
assert run107['released'] and not run107['model_forward']
lesson=doc(record+'lesson.json')
assert lesson==read(ROOT/record/'lesson.json')
assert len(lesson['frames'])==13 and len(lesson['views'])==3
pairs={}
for v,prev in zip(lesson['views'],run107['views'],strict=True):
    assert all(prev[k]==value for k,value in v.items())
    positions=v['indices']
    padded=positions+positions[-1:]*(len(positions)%2)
    groups=[]
    for i,(a,b) in enumerate(zip(padded[::2],padded[1::2],strict=True)):
        ms=[lesson['frames'][k]['ms'] for k in (a,b)]
        center=sum(ms)//2
        tag=v['time_strings'][i]
        assert tag==f'<{(a/25+b/25)/2:.1f} seconds>'
        groups.append(dict(frames=[a,b],ms=ms,center=center,padded=a==b,tag=tag))
    assert 6*len(groups)==v['visual_positions']
    pairs[v['id']]=groups
assert [g['center'] for g in pairs['D02-all13'] if g['tag']=='<0.3 seconds>']==[260,340]
assert sum(g['padded'] for group in pairs.values() for g in group)==1
assert sum(v['raw']==v['reference'] for v in lesson['views'])==1

external={}
def frozen(x):
    path=x['path']
    if path.startswith('.references/'):
        b=(ROOT/path).read_bytes()
    elif path in sources:b=files[path]
    else:
        b=git(PIN,path)
        external[path]=sha(b)
    assert x['bytes']==len(b) and x['sha256']==sha(b),path
    return json.loads(b)
inputs=[frozen(r) for r in d['sources']]
assert len(inputs)==10
for group,fields in d['model_config'].items():
    assert all(inputs[-1][group+'_config'][k]==v for k,v in fields.items())
a=inputs[1]
assert len(a)==23 and run107['timeline']['results']==d['sources'][1]['sha256']
assert d['timeline']['source']==a[0]['source']
assert len(d['timeline']['baselines'])==14 and all(row in a for row in d['timeline']['baselines'])
for media in inputs[2:5]:
    k=media['id']
    o=media['observations']
    expected=d['alignment'][k]
    assert media['passed']
    for field in ['alignment','video_times']:assert expected[field]==o[field]==run107['observations'][k][field]
    for r,stream in zip(expected['stream_origins'],o['metadata']['streams'],strict=True):
        assert all(stream[name]==v for name,v in r.items())
for k,v in d['metric_observations'].items():assert inputs[6][k]==v
assert d['parser_observations']==inputs[7]['parser']
assert d['exercises']=={r['id']:r for r in inputs[8]['cases']}
counts=[]
for e,s in zip(d['denominator_observations'],inputs[7]['scores'],strict=True):
    assert all(s[k]==v for k,v in e.items())
    questions=[q for v in frozen(s['input']) for q in v['questions']]
    assert len({q['question_id'] for q in questions})==len(questions)==s['expected_questions']==900
    parsed=[q for q in questions if q['response'] in ['A','B','C','D']]
    hits=sum(q['response']==q['answer'] for q in parsed)
    assert len(parsed)==s['parsed'] and hits==s['correct']
    counts.append([len(questions),len(parsed),hits])
assert counts==[[900,900,300],[900,300,300],[900,0,0]]
structures={}
for key,n in [('videomae-c1-first',10),('qwen3vl-c2-retry',34),('timesformer-c3-first',13)]:
    r=result(key+'-v1/report')
    assert r['passed'] and len(r['cases'])==n
    if 'qwen' in key:
        assert all(c['status']=='passed' for c in r['cases'])
        groups=Counter(c['category'] for c in r['cases'])
        assert groups==dict(normal=17,upstream_observation=3,project_rejection=14)
    else:
        assert all(c['passed'] for c in r['cases']+r.get('rejections',[]))
        if 'videomae' in key:assert len(r['rejections'])==8
    structures[key]=n

def sample(src,policy,count=0,queries=None,max_error=None):
    unit=F(*src['time_base'])
    zero=int(src['origin_tick'])
    end=(int(src['end_tick'])-zero)*unit
    frames=src['frames']
    times=[(int(row['pts_tick'])-zero)*unit for row in frames]
    if queries is None:queries=[F(2*i+1,2*count)*end for i in range(count)]
    def select(t):
        if not 0<=t<end:return None,'out_of_segment',None
        if not times:return None,'no_frame',None
        if policy=='nearest_pts':
            i=min(range(len(times)),key=lambda j:(abs(times[j]-t),j))
        else:
            i=max((j for j,u in enumerate(times) if u<=t),default=-1)
            if i<0:return None,'uncovered' if policy=='hold_interval' else 'no_past_frame',None
        error=times[i]-t
        if policy=='hold_interval':
            dur=frames[i]['duration_tick']
            if dur is None:return None,'unknown_duration',None
            if -error>=int(dur)*unit:return None,'uncovered',None
        elif max_error is not None and abs(error)>F(max_error):return None,'too_far',None
        return frames[i]['frame_id'],'selected',str(error)
    rows=[select(F(t)) for t in queries]
    hits=[f for f in frames if any(row[0]==f['frame_id'] for row in rows)]
    n=sum(row[0] is not None for row in rows)
    return dict(frames=[r[0] for r in rows],statuses=[r[1] for r in rows],signed_errors=[r[2] for r in rows],
                successes=n,success_fraction=str(F(n,len(rows))) if rows else None,
                unique_frames=len(hits),unique_contents=len({x['content_id'] for x in hits}),
                lamp_evidence='observed' if any(x['state']['lamp_on'] for x in hits) else 'unobserved')
for row in d['timeline']['baselines']:
    for k,v in sample(row['source'],**row['arguments']).items():assert row['result'][k]==v,(row['id'],k,v)
samples=[]
for policy in ['nearest_pts','causal_previous','hold_interval']:
    for tol in ([None] if policy=='hold_interval' else [None,40,50,80]):
        for n in range(1,17):
            out=sample(d['timeline']['source'],policy,n,max_error=None if tol is None else F(tol,1000))
            samples.append([policy,str(tol) if tol else 'none',n,out])
probes=[]
for profile in ['complete','gap','unknown']:
    s=deepcopy(d['timeline']['source'])
    if profile=='gap':s['frames'][3]['duration_tick']='40'
    if profile=='unknown':s['frames'][-1]['duration_tick']=None
    for ms in [0,40,120,160,195,200,250,320,440,500,515,520]:
        row=sample(s,'hold_interval',queries=[F(ms,1000)])
        probes.append([profile,ms,row['frames'][0],row['statuses'][0]])

def iou(a,b):
    overlap=max(0,min(a[1],b[1])-max(a[0],b[0]))
    return F(overlap,a[1]-a[0]+b[1]-b[0]-overlap)
m=d['metrics']
for c in m['iou_cases']:assert str(iou(c['gt'],c['prediction']))==c['expected_project']
for c in m['ranking_cases']:
    best=[max((iou(q['gt'],p) for p in q['predictions'][:c['k']]),default=0) for q in m['queries']]
    assert sum(x>=F(c['threshold']) for x in best)==c['expected_project_ge_correct']
    assert sum(x>F(c['threshold']) for x in best)==c['expected_project_gt_correct']
example=m['coupled_nms']
assert iou(*example['predictions'])==F(3,8)
for name in ['low','high']:
    threshold=F(str(example[name+'_threshold']))
    keep=[0,1] if F(3,8)<=threshold-F(1,20) else [0]
    assert keep==example['expected_'+name+'_picks']
    assert int(any(iou(example['gt'],example['predictions'][i])>=threshold for i in keep))==example['expected_'+name+'_correct']

ex=d['exercises']
assert len(ex)==6
e=ex['E01']['expected']
for label,values in e.items():
    b=next(x['result'] for x in a if x['id']==label)
    if len(values)==4:assert [b[k] for k in ('successes','unique_frames','unique_contents','lamp_evidence')]==values
    else:assert [b['frames'][0],b['signed_errors'][0] or b['statuses'][0]]==values
x=ex['E02']['input']
v=F(x['lamp_pts'])*F(x['video_time_base'])-F(x['video_origin'])
rel=F(x['audio_sample'],x['sample_rate'])
u=rel+F(x['audio_origin'])-F(x['video_origin'])
c=F(x['crop'])
values=[v,u,u-v,rel-v,rel-u,u-c,v-c,F(x['video_origin'])+c]
assert [str(f) for f in values]==[ex['E02']['expected'][k] for k in ('lamp','pulse','correct_difference','independent_zero_difference','extra_shift','cropped_pulse','cropped_lamp','absolute_offset')]
x=ex['E03']['input']
t=x['frames']//x['temporal']
spatial=x['height']*x['width']//x['patch']**2
tokens=t*spatial
width=x['patch']**2*x['channels']*x['temporal']
visual=tokens//x['merge']**2
kv=2*x['layers']*x['kv_heads']*x['head_dim']*x['bytes_per_scalar']
mem=kv*x['cache_length']
assert ex['E03']['expected']==dict(raw_blocks=tokens,scalars_per_block=width,packed_scalars=tokens*width,visual_tokens=visual,
        large_raw_blocks=4*tokens,large_visual_tokens=4*visual,large_packed_scalars=4*tokens*width,
        group_attention_items=t*spatial**2,joint_attention_items=tokens**2,KV_bytes_per_token=kv,KV_bytes=mem,
        KV_MiB=mem//2**20,batch4_KV_MiB=4*mem//2**20)
x=ex['E04']['input']
total=x['time_blocks']*x['spatial_grid'][0]*x['spatial_grid'][1]
masked=int(total*F(x['mask_ratio']))
den=x['batch']*masked*x['target_scalars']
num=den*x['constant_error']**2
vals=list(map(F,x['channel_values']))
mean=sum(vals)/len(vals)
ss=sum((v-mean)**2 for v in vals)
assert ex['E04']['expected']==dict(masked=masked,visible=total-masked,loss_denominator=den,squared_error_sum=num,
    MSE=str(F(num,den)),wrong_block_only_MSE=str(F(num,x['batch']*masked)),mean=str(mean),
    unbiased_variance=str(ss/(len(vals)-1)),population_variance=str(ss/len(vals)))
x=ex['E05']['input']
score=iou(x['gold'],x['prediction'])
assert ex['E05']['expected']==dict(full_accuracy=str(F(x['correct'],x['questions'])),coverage=str(F(x['parseable'],x['questions'])),
    conditional_accuracy=str(F(x['correct'],x['parseable'])),IoU=str(score),threshold_hits=[score>=F(t) for t in x['thresholds']])
x=ex['E06']['input']
ns=x['counts']
sums=x['gradient_sums']
n=sum(map(sum,ns))
s=sum(map(sum,sums))
lr=F(x['lr'])
grad=F(s,n)
scaled=[F(sum(r)*x['world_size'],n) for r in sums]
weight=F(x['initial_weight'])-lr*grad
assert ex['E06']['expected']==dict(N=n,gradient_sum=s,correct_gradient=str(grad),
    mean_of_rank_means=str(sum(F(sum(r),sum(c)) for r,c in zip(sums,ns))/2),
    mean_of_micro_means=str(sum(F(g,k) for r,c in zip(sums,ns) for g,k in zip(r,c))/4),
    scaled_rank_gradients=list(map(str,scaled)),DDP_gradient=str(sum(scaled)/2),extra_accumulation_division=str(grad/2),
    first_weight=str(weight),second_weight=str(weight-lr*F(x['tail_gradient_sum'],x['tail_count'])),
    wrong_tail_weight=str(weight-lr*F(x['tail_gradient_sum'],n)))
import shlex,shutil
def example(language):
    snippet,=re.findall('^'+chr(96)*3+language+r'\n(.*?)\n'+chr(96)*3,page,re.M|re.S)
    return snippet
assert subprocess.check_output([sys.executable,'-B','-c',example('python')]).strip()==b'3/25 120'
command=shlex.split(example('sh'))
assert command[0]=='ffprobe' and command[-1]=='clip.mp4' and digest(Path(shutil.which('ffprobe')))==run107['tools']['ffprobe']
with TemporaryDirectory(dir=ROOT/'tmp') as folder:
    path=Path(folder)/'B01-preview.mp4'
    path.write_bytes(files['docs/public/labs/video-selection/'+path.name])
    ff=json.loads(subprocess.check_output([*command[:-1],path.name],cwd=folder))
assert not path.parent.exists()
stream,=ff['streams']
assert F(stream['time_base'])==F(1,12800) and stream['start_pts']==0
assert len(ff['frames'])==13 and [f['pts'] for f in ff['frames']]==list(range(0,13*512,512))
assert all(f['duration']==512 for f in ff['frames'])
ff_times=[int(1000*f['pts']*F(stream['time_base'])) for f in ff['frames']]
assert ff_times==run107['preview']['preview']['pts_ms']
cases=d
scores=dict(pts_ms=ff_times,pairs=pairs,lesson=lesson,samples=samples,probes=probes,counts=counts,structures=structures,
            clip=run107['preview']['preview'],config=d['sources'][-1]['sha256'])
extras=dict(pin=PIN,archive=archive,sources=sources,assets=assets,external=external,scores=scores,cpu=digest(cpu),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
