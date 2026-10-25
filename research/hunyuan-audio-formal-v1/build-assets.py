"""Curate rule examples and existing neural WAVs; no model execution."""
from pathlib import Path
import hashlib,json,shutil,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/153-beat-preservation';A=R/'docs/public/labs/153-beat-preservation'
sys.path.insert(0,str(L))
import numpy as np
from PIL import Image
from protocol import Store,canonical,sha,controls_bytes,wav_read,write_bytes,write_json,new_dir
from scene import base_controls,edit_controls,render_wav,frame_y
from scoring import Scorer,extract_controls,truth_controls,rmse

new_dir(A);mapping=[]
def asset(source,name,role):
    raw=source.read_bytes();write_bytes(A/name,raw);mapping.append({'source':source.relative_to(R).as_posix(),'asset':name,'bytes':len(raw),'sha256':sha(raw),'role':role})
def public_json(name,obj,role):
    raw=canonical(obj);write_bytes(A/name,raw);mapping.append({'source':'derived by research/hunyuan-audio-formal-v1/build-assets.py','asset':name,'bytes':len(raw),'sha256':sha(raw),'role':role})

package=json.loads((R/'research/beat-preservation-recovery-v1/package-manifest.json').read_text(encoding='utf8'))
archive=R/'research/beat-preservation-recovery-v1/beat-preservation-workflow-v1.zip';assert sha(archive.read_bytes())==package['zip_sha256']
asset(archive,'beat-preservation-workflow-v1.zip','verified complete CPU workflow package; no checkpoints')
for p in sorted(L.iterdir()):
    if p.is_file() and p.suffix in ('.py','.md','.json','.txt'):asset(p,p.name+('.txt' if p.suffix in ('.py','.md') else ''),'reader source or frozen contract')
for name in ['timed-scores-v2','pooled-scores-v2','training-check-v1','sampling-recovery-v1','generation-state-check-v1','read-audit-check-v1','evaluation-check-v2']:
    asset(L/'results/recovery-v1'/name/'results.json','results/'+name+'.json','existing bounded CPU evidence')

store=Store(L/'data-v1');plan=store.json('plan.json','plan');worlds=store.rows('worlds.jsonl','worlds');world=next(w for w in worlds if w['world_id']==min(plan['smoke_world_ids']));tasks=store.rows('tasks.jsonl','tasks');scorer=Scorer(L/'data-v1')
video=store.json(world['video'],'video');seen={}
for index,ref in enumerate(video['frames']):
    y=frame_y(index,world['video_event_frames'])
    if y not in seen:
        seen[y]=ref;asset(L/'data-v1'/ref['path'],f'frames/y{y}.png','original rule frame; not a neural image')
asset(L/'data-v1'/world['source_audio'],'reference/source.wav','original rule audio; legal E input, not a G model input')
alignment=json.loads((L/'results/alignment-v1/results.json').read_text(encoding='utf8'))
clock={'version':'bp-clock-reference-v1','templates':plan['templates'],'defaultTemplate':world['template_id'],'defaultFrame':world['video_event_frames'][0],'videoFPS':12,'audioRate':50,'videoFrames':48,'audioFrames':200,'duration':4,'methods':alignment['methods'],'events':alignment['rows'],'frameAssets':{str(y):f'/labs/153-beat-preservation/frames/y{y}.png' for y in seen},'scope':'original rule coordinates; no model or audio quality claim'}
public_json('interactive/clock.json',clock,'exact clock comparison from existing independent audit')
theme_data=R/'docs/.vitepress/theme/data/beat-preservation-clock.json';write_bytes(theme_data,canonical(clock))

labels=['按画面配三声','第1声幅度减半','去掉第1声','第2声幅度减半','去掉第2声','第3声幅度减半','去掉第3声','只去掉背景']
variants=[('correct','规则答案'),('copy','直接复制原声'),('silence','全部静音'),('late','声响全部晚40毫秒'),('extra','额外多响一声'),('half','短音全部再减半'),('background','把背景全部删掉'),('timed','timed：第6步输出'),('pooled','pooled：第6步输出')]
index={'version':'bp-public-evidence-v1','world_id':world['world_id'],'video_event_frames':world['video_event_frames'],'control_starts':world['control_starts'],'classes':world['classes'],'frequencies':[400,700,1100,100],'duration':4,'controlRate':50,'sourceAudio':'/labs/153-beat-preservation/reference/source.wav','tasks':[],'variants':[{'id':k,'label':v,'kind':'model' if k in ('timed','pooled') else 'rule'} for k,v in variants],'cases':[],'main_quality':{'requests':64,'protocol':64,'strict':0,'max_training_updates':6},'audio_listened':False}
base=base_controls(world);fixtures=new_dir(D/'rule-fixtures');case_audit=[]
for v in range(8):
    task=next(t for t in tasks if t['world_id']==world['world_id'] and t['variant']==v);target=edit_controls(base,world,v)
    index['tasks'].append({'id':v,'label':labels[v],'instruction':task['instruction'],'family':task['family'],'request_id':task['task_id']})
    for variant,label in variants:
        case_id=f't{v}-{variant}';model_case=variant in ('timed','pooled')
        if model_case:
            directory=L/'results/recovery-v1'/(variant+'-'+task['family']+'-v2');entries=[json.loads(line) for line in (directory/'outputs.jsonl').read_text(encoding='utf8').splitlines()];entry=next(e for e in entries if e['request_id']==task['task_id']);wb=(directory/entry['wav']).read_bytes();rb=(directory/entry['raw']).read_bytes();wav_source=directory/entry['wav']
        else:
            controls=target.copy()
            if variant=='copy':controls=base.copy()
            elif variant=='silence':controls[:]=0
            elif variant=='late':controls[:,:3]=np.roll(controls[:,:3],2,axis=0)
            elif variant=='extra':controls[2:6,world['classes'][0]]=.12*np.array([1,.6,.3,.1],dtype=np.float32)
            elif variant=='half':controls[:,:3]*=.5
            elif variant=='background':controls[:,3]=0
            directory=fixtures/case_id;directory.mkdir();wb,_=render_wav(controls);rb=controls_bytes(controls);write_bytes(directory/'audio.wav',wb);write_bytes(directory/'raw.npy',rb)
            entry={'request_id':task['task_id'],'status':'ok','wav':'audio.wav','raw':'raw.npy','wav_sha256':sha(wb),'raw_sha256':sha(rb)};write_json(directory/'entry.json',entry);wav_source=directory/'audio.wav'
        result=scorer.score(task['task_id'],directory,entry);assert result['protocol'];assert result['strict']==all(result['conditions'].values())
        if variant=='correct':assert result['strict']
        if model_case:assert not result['strict']
        samples,_=wav_read(wb);observed=extract_controls(samples[:,0]);truth=truth_controls(world,v)
        change_error=None
        if v==7:change_error=rmse(observed[:,3],truth[:,3]);change_limit=.003
        elif v:
            event=(v-1)//2;k=world['control_starts'][event];c=world['classes'][event];change_error=rmse(observed[k:k+4,c],truth[k:k+4,c]);change_limit=.005
        else:change_limit=None
        change=None if change_error is None else change_error<=change_limit
        record={'id':case_id,'task':v,'variant':variant,'label':label,'kind':'model' if model_case else 'rule','wav':'/labs/153-beat-preservation/examples/'+case_id+'.wav','curve':'/labs/153-beat-preservation/interactive/cases/'+case_id+'.json','result':result,'target_window_error':change_error,'target_window_limit':change_limit,'target_window_pass':change,'neural_updates':6 if model_case else None}
        asset(wav_source,'examples/'+case_id+'.wav',record['kind']+' output; actual WAV graded')
        public_json('interactive/cases/'+case_id+'.json',{'id':case_id,'observed':observed.round(7).T.tolist(),'target':truth.round(7).T.tolist(),'display_decimal_places':7,'scoring_uses_unrounded_WAV_projection':True},'display of actual WAV FFT and known rule target')
        index['cases'].append(record);case_audit.append({'id':case_id,'kind':record['kind'],'request_id':task['task_id'],'wav_sha256':sha(wb),'raw_sha256':sha(rb),'source_directory':directory.relative_to(R).as_posix(),'strict':result['strict'],'protocol':True})
public_json('interactive/index.json',index,'56 rule cases and 16 curated existing neural outputs; no new training')
asset(R/'LICENSE.md','BOOK-LICENSE.txt','book license')
public_json('asset-map.json',mapping.copy(),'source and output mapping')
manifest=[{'path':p.relative_to(A).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(A.rglob('*')) if p.is_file()]
write_bytes(A/'SHA256SUMS.txt',''.join(f"{m['sha256']}  {m['path']}\n" for m in manifest).encode())
write_json(D/'interactive-reference.json',{'passed':True,'world':world,'rule_cases':56,'existing_neural_cases':16,'cases':case_audit,'new_neural_calls':0,'new_optimizer_updates':0,'audio_listened':False})
write_json(D/'assets.json',{'archive_sha256':package['zip_sha256'],'archive_members':9593,'archive_bytes':package['zip_bytes'],'asset_files':len(manifest)+1,'assets':manifest,'Lab_files_modified':False,'new_model_runs':0})
print(json.dumps({'passed':True,'assets':len(manifest)+1,'rule_cases':56,'existing_neural_cases':16,'new_model_runs':0}))
