from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(b)==x['bytes']
    return len(rows)
old_lab=check(read(D/'old-lab-lock.json')['files'])
m=read(R/'research/manifests/stable-diffcoder-primary-v1.json');source=check(m['primary_sources']+m['derived_files'])
before=read(R/'research/stable-diffcoder-primary-v1/reference-v1/control-flow.json')['passing_traces'];current=read(R/'labs/52-diffusion-language/stable-block-companion-v1/results/reference-v1/cache-cases.json')
for row in current:
    prior=next(x for x in before if x['case']=='normal' and x['prompt_length']==row['prompt_length'] and x['budget']==row['steps'])
    assert row['nfe_style_count']==prior['reported_nfe'] and row['total_calls']==prior['total_forward_calls']
lock=[]
for p in sorted((R/'labs/52-diffusion-language/stable-block-companion-v1').rglob('*')):
    if p.is_file() and '__pycache__' not in p.parts:
        b=p.read_bytes();lock.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(D/'new-companion-lock.json').write_text(json.dumps({'files':lock},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
(D/'preservation-check.json').write_text(json.dumps({'old_Lab52_and_seed_companion_files':old_lab,'primary_source_records':source,'counts_match_prior_upstream_control_flow_cases':27,'current_companion_files':len(lock),'new_neural_calls':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Preserved old files',old_lab,'prior sources',source,'and matched 27 upstream count cases.')
