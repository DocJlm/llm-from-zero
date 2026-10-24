"""Build original, fully enumerated Lab153 data. Refuse any existing output."""
from pathlib import Path
import argparse
from protocol import *
from scene import all_worlds,pixel_frame,png_bytes,frame_y,base_controls,edit_controls,render_wav,task_for

def build(output):
    plan_bytes=(Path(__file__).parent/'plan.json').read_bytes();plan=parse_json(plan_bytes)
    b=Builder(output);b.put('plan.json',plan_bytes,'plan')
    contract={'version':VERSION,'design':'beat-preservation-design-v2','video':{'frames':48,'fps':[12,1],'shape':[24,24],'pixels':{'background':250,'line':144,'circle':48}},'audio':{'sample_rate':8000,'samples':32000,'channels':1,'sample_width':2,'frequencies':list(FREQS)},'controls':{'frames':200,'rate':50,'tracks':4,'dtype':'float32-le','scales':SCALES.tolist()},'G_instruction_has_amplitude':True,'inference_G_E_physical_roots_separate':True,'target_waveforms':'defined by target controls and carrier basis; not all stored','vocabulary':VOCAB,'expected_worlds':768,'expected_requests':6144}
    b.json('data-contract.json',contract,'contract')
    images={}
    for y in (4,12,20):
        raw=png_bytes(pixel_frame(y));name='frames/'+sha(raw)+'.png';b.put(name,raw,'frame');images[y]={'path':name,'sha256':sha(raw)}
    videos={}
    for t,events in enumerate(plan['templates']):
        obj={'version':'bp-video-v1','fps':[12,1],'frame_count':48,'shape':[24,24],'frames':[images[frame_y(i,events)] for i in range(48)]};name=f'video/v{t:03d}.json';b.json(name,obj,'video');videos[t]=name
    worlds=all_worlds(plan);tasks=[]
    for w in worlds:
        wid=w['world_id'];base=base_controls(w);wav,_=render_wav(base)
        w['video']=videos[w['template_id']];w['source_audio']=f'source/w{wid:04d}.wav';w['source_control']=f'source/w{wid:04d}.npy'
        b.put(w['source_audio'],wav,'source_audio');b.put(w['source_control'],controls_bytes(base),'source_control')
        for v in range(8):
            task=task_for(w,v);task['input_video']=w['video'] if v==0 else None;task['input_audio']=None if v==0 else w['source_audio']
            task['target_control']=w['source_control'] if v==0 else f'target/t{task["task_id"]:06d}.npy'
            if v:b.put(task['target_control'],controls_bytes(edit_controls(base,w,v)),'target_control')
            tasks.append(task)
        if (wid+1)%128==0:print(f'worlds {wid+1}/768',flush=True)
    b.put('worlds.jsonl',jsonl_bytes(worlds),'worlds');b.put('tasks.jsonl',jsonl_bytes(tasks),'tasks')
    b.json('split.json',{'world_ids':{s:[w['world_id'] for w in worlds if w['split']==s] for s in ['train','dev','test']},'task_ids':{s:[t['task_id'] for t in tasks if t['split']==s] for s in ['train','dev','test']}},'split')
    m=b.finish('master',{'plan_sha256':sha(plan_bytes),'world_count':len(worlds),'task_count':len(tasks)})
    print(json.dumps({'identity':m['identity'],'files':len(m['files'])+1,'bytes':sum(x['bytes'] for x in m['files'].values()),'worlds':768,'tasks':6144,'frame_references':768*48,'unique_frame_files':3}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();build(a.output)
