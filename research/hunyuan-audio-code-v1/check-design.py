"""Enumerate proposed worlds and round-trip eight rule PCM signals in memory.
This is design validation, not the Lab153 dataset or a neural generation run.
"""
from pathlib import Path
from itertools import combinations,permutations
import random,json,hashlib,sys,io,wave,math
import numpy as np
D=Path(__file__).resolve().parent
checks=[]
def check(name,ok,detail=None):checks.append({'name':name,'passed':bool(ok),'detail':detail});assert ok,name
pool=[x for x in combinations(range(6,42),3) if x[1]-x[0]>=8 and x[2]-x[1]>=8]
templates=random.Random(153).sample(pool,32);order=list(range(32));random.Random(9153).shuffle(order)
splits={'train':order[:24],'dev':order[24:28],'test':order[28:]};perms=list(permutations(range(3)));strengths=[(.12,.16,.20),(.20,.12,.16)];backgrounds=[.04,.08]
check('finite time template candidate count',len(pool)==1540)
check('32 unique templates',len(set(templates))==32)
check('template partitions disjoint complete',len(set(sum(splits.values(),[])))==32)
worlds=[];counts={key:0 for key in splits}
for t,event_frames in enumerate(templates):
    split=next(k for k,ids in splits.items() if t in ids)
    ks=[(2*j*50+12)//24 for j in event_frames]
    assert all(k+3<200 for k in ks) and min(b-a for a,b in zip(ks,ks[1:]))>=4
    for c,p in enumerate(perms):
        for s,amps in enumerate(strengths):
            for b,bg in enumerate(backgrounds):
                wid=(((t*6+c)*2+s)*2+b);worlds.append({'world_id':wid,'template_id':t,'permutation_id':c,'strength_id':s,'background_id':b,'split':split,'video_event_frames':event_frames,'control_starts':ks,'classes':p,'amplitudes':amps,'background':bg});counts[split]+=1
check('all world IDs unique contiguous',sorted(w['world_id'] for w in worlds)==list(range(768)))
check('world split count',counts=={'train':576,'dev':96,'test':96})
check('request split count',{k:v*8 for k,v in counts.items()}=={'train':4608,'dev':768,'test':768})
errors=[abs(k/50-j/12) for w in worlds for k,j in zip(w['control_starts'],w['video_event_frames'])]
check('time quantization at most 10ms',max(errors)<=.01+1e-12,max(errors))
check('all video events have before/after frame',all(0<j<47 for t in templates for j in t))
check('event supports do not overlap',all(w['control_starts'][i+1]-w['control_starts'][i]>=4 for w in worlds for i in (0,1)))
check('half volume remains above event threshold',min(x for triple in strengths for x in triple)/2>.04)
check('fixed rendering range prevents clipping',3*.25+.1<=.85+1e-12)
check('explicit attention matrix arithmetic',8*4*455**2*4==26499200)
check('complete optimizer design budget',2*3*2000==12000)
check('complete evaluation request design',2*3*96*8==4608)
sample=np.arange(160,dtype=np.float64);freq=np.array([400,700,1100,100]);basis=np.sin(2*np.pi*freq[:,None]*sample[None,:]/8000)
gram=2*basis@basis.T/160
check('four discrete carrier bases orthogonal',np.max(np.abs(gram-np.eye(4)))<1e-12)
def controls(w):
    a=np.zeros((200,4),dtype=np.float64);a[:,3]=w['background']
    for k,c,amp in zip(w['control_starts'],w['classes'],w['amplitudes']):a[k:k+4,c]=np.array([1,.6,.3,.1])*amp
    return a
def encode_decode(a):
    samples=(a@basis).reshape(-1)
    assert np.max(np.abs(samples))<1
    pcm=np.rint(samples*32767).astype('<i2');buf=io.BytesIO()
    with wave.open(buf,'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000);f.writeframes(pcm.tobytes())
    payload=buf.getvalue()
    with wave.open(io.BytesIO(payload),'rb') as f:
        shape=(f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes());raw=f.readframes(f.getnframes())
    decoded=np.frombuffer(raw,dtype='<i2').astype(np.float64)/32767
    recovered=decoded.reshape(200,160)@basis.T*2/160
    return shape,recovered,hashlib.sha256(payload).hexdigest(),len(payload)
signals=[]
chosen=[next(w for w in worlds if w['template_id']==t and w['permutation_id']==0 and w['strength_id']==0 and w['background_id']==0) for t in splits['test']]
for w in chosen:
    a=controls(w);e=a.copy();k=w['control_starts'][1];c=w['classes'][1];e[k:k+4,c]*=.5
    for kind,arr in [('generation-oracle',a),('second-event-half',e)]:
        shape,rec,sha,n=encode_decode(arr);err=float(np.max(np.abs(rec-arr)))
        check(f'PCM protocol world{w["world_id"]} {kind}',shape==(1,2,8000,32000))
        check(f'PCM amplitude recovery world{w["world_id"]} {kind}',err<3e-5,err)
        detected=[int(np.flatnonzero(rec[:,cl]>.04)[0]) for cl in w['classes']]
        check(f'PCM onset identity world{w["world_id"]} {kind}',detected==w['control_starts'])
        signals.append({'world_id':w['world_id'],'kind':kind,'bytes':n,'sha256':sha,'max_amplitude_error':err,'location':'memory only; no WAV written','neural':False})
check('planned smoke requests per model',len(chosen)*8==32)
check('GPU global batch invariant',all(g*(8//g)==8 for g in [1,2,4,8]))
plan={'version':'beat-preservation-design-v1','proposed_lab_id':153,'python':sys.version.split()[0],'template_sampling_seed':153,'split_seed':9153,'templates':templates,'split_templates':splits,'worlds':worlds,'world_count':768,'request_count':6144,'world_split_counts':counts,'smoke_world_ids':[w['world_id'] for w in chosen],'implementations_exist':False}
with (D/'design-world-plan.json').open('x',encoding='utf8') as f:json.dump(plan,f,ensure_ascii=False,indent=2);f.write('\n')
out={'passed':True,'checks':checks,'check_count':len(checks),'in_memory_rule_WAV_roundtrips':signals,'neural_forward':0,'optimizer_updates':0,'media_saved':False,'media_listened':False,'Lab153_implemented':False,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'design_sha256':hashlib.sha256((D/'experiment-design.md').read_bytes()).hexdigest()}
with (D/'design-check-v1.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(checks),'worlds':len(worlds),'requests':6144,'memory_only_rule_wavs':len(signals),'Lab153_implemented':False}))
