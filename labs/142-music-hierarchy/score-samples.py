from pathlib import Path
import argparse,math
from common import load,read_lines,require,fresh,save,integer
from worlds import validate_dataset,dataset_id
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--samples',nargs='+',required=True);p.add_argument('--output',required=True);a=p.parse_args();ws=read_lines(Path(a.data)/'worlds.jsonl');rs=read_lines(Path(a.data)/'requests.jsonl');validate_dataset(ws,rs);did=dataset_id(ws,rs);byid={w['id']:w for w in ws};rows=[]
for path in a.samples:
    s=load(path);require(s['data_id']==did and s['world_id'] in byid,'Sample identity mismatch');w=byid[s['world_id']];require(s['split']==w['split'] and s['condition_tokens']==w['condition_tokens'],'Sample conditions/split mismatch');n=s['generated_frames'];require(integer(n,1,len(w['features'])) and len(s['features'])==n and all(len(v)==8 and all(type(x) in (int,float) and math.isfinite(x) for x in v) for v in s['features']),'Sample shape/value invalid')
    mse=sum((x-y)**2 for v,u in zip(s['features'],w['features']) for x,y in zip(v,u))/(n*8);pitch=sum(abs(v[0]-u[0])*96 for v,u in zip(s['features'],w['features']))/n
    rows.append({'world_id':w['id'],'split':w['split'],'covered_frames':n,'total_frames':len(w['features']),'feature_MSE_unclipped':mse,'mean_pitch_control_error_semitones':pitch,'section_control_threshold_accuracy':sum((v[7]>=.5)==(u[7]>=.5) for v,u in zip(s['features'],w['features']))/n,'ar_updates':s['ar_updates'],'flow_updates':s['flow_updates']})
out=fresh(a.output);save(out/'scores.json',{'rows':rows,'samples':len(rows),'scope':'Numeric feature-prefix diagnostics;not full songs,ASR,listening,independent worldquality or formatgeneralization','all_failures_and_world_pairing_required_for_full_evaluation':True});print(rows)
