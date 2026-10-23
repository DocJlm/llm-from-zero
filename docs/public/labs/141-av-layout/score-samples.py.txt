"""Predeclared numeric feature metrics; no perceptual or real-audio quality claims."""
from pathlib import Path
import argparse,math
from common import load,read_lines,fresh,save,digest,number,require
from worlds import validate_dataset
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--samples',nargs='+',required=True);p.add_argument('--output',required=True);a=p.parse_args();root=Path(a.data)
worlds=read_lines(root/'worlds.jsonl');requests=read_lines(root/'requests.jsonl');validate_dataset(worlds,requests);data_id=digest({'worlds':worlds,'requests':requests});world_by_id={w['id']:w for w in worlds};request_by_id={r['id']:r for r in requests};rows=[];seen=set()
for path in a.samples:
    s=load(path);identity=(s['request_id'],s['seed']);require(identity not in seen,'Duplicate request/seed would overweight a sample');seen.add(identity)
    require(s['request_id'] in request_by_id and s['data_id']==data_id,'Sample identity/data mismatch');r=request_by_id[s['request_id']];w=world_by_id[r['world_id']]
    require(s['split']==r['split'] and s['video_shape']==[8,4,4,3] and s['audio_shape']==[2,8,1],'Sample split/shape mismatch')
    v=s['video'];audio=s['audio'];require(len(v)==384 and len(audio)==16 and all(number(x) for x in v+audio),'Nonfinite/invalid output features')
    vmse=sum((x-y)**2 for x,y in zip(v,w['target']['video']))/384;amse=sum((x-y)**2 for x,y in zip(audio,w['target']['audio']))/16
    peak=max(range(16),key=lambda i:audio[i]);detected=audio[peak]>.5;true_index=w['parameters']['side']*8+w['parameters']['event']
    rows.append({'request_id':s['request_id'],'world_id':r['world_id'],'mode':r['mode'],'split':r['split'],'seed':s['seed'],'video_MSE_unclipped':vmse,'audio_MSE_unclipped':amse,'audio_peak_threshold':.5,'event_detected':detected,'predicted_channel':peak//8 if detected else None,'predicted_event_tick':peak%8 if detected else None,'audio_event_exact':detected and peak==true_index,'checkpoint_training_updates':s['checkpoint_training_updates']})
out=fresh(a.output);save(out/'scores.json',{'scope':'Numeric RGB/stereo-event features only; no video naturalness, listening or model-family benchmark','samples':len(rows),'worlds':len({x['world_id'] for x in rows}),'rows':rows,'mean_video_MSE':sum(x['video_MSE_unclipped'] for x in rows)/len(rows),'mean_audio_MSE':sum(x['audio_MSE_unclipped'] for x in rows)/len(rows),'event_exact_fraction':sum(x['audio_event_exact'] for x in rows)/len(rows),'paired_world_uncertainty_not_estimated':True});print(f'Scored{len(rows)}numeric feature samples')
