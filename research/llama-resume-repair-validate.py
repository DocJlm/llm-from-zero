"""Bounded Lab45/46 repair acceptance; never overwrite a report or run directory."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/llama-resume-repair-validation'
OUT.mkdir(exist_ok=False)
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def run(label,script,args=(),cwd=OUT):
    r=subprocess.run([sys.executable,'-B','-X','utf8',str(script),*map(str,args)],cwd=cwd,env=ENV,text=True,capture_output=True,encoding='utf8')
    (OUT/f'{label}.txt').write_text(r.stdout+r.stderr,encoding='utf8')
    return r

before=read(ROOT/'research/reading/llama-resume-audit-v3/audit.json')
archive=read(ROOT/'research/reading/llama-resume-before/manifest.json')
assert all(sha(ROOT/r['archive'])==r['sha256'] and (ROOT/r['archive']).stat().st_size==r['bytes'] for r in archive['files'])
checks=[]
for name in ['45-llama-supervision','46-llama-routing']:
    result=run(f'{name}-checks',ROOT/'labs'/name/'checks.py')
    assert result.returncode==0,result.stderr
    checks.append({'lab':name,'returncode':result.returncode})
    for source in read(ROOT/'labs'/name/'sources.json')['sources']:
        assert sha(ROOT/source['local_snapshot'])==source['sha256']

lab=ROOT/'labs/46-llama-routing'
reference=lab/'results/reference-v2.json'
r=run('46-reference-v2',lab/'run_lab.py',['--output',reference],cwd=ROOT)
assert r.returncode==0,r.stderr
foreign=OUT/'46-foreign-cwd.json'
r=run('46-foreign-cwd',lab/'run_lab.py',['--output',foreign])
assert r.returncode==0,r.stderr
assert foreign.read_bytes()==reference.read_bytes()
digest=sha(foreign)
r=run('46-overwrite-refusal',lab/'run_lab.py',['--output',foreign])
assert r.returncode!=0 and 'FileExistsError' in r.stderr and sha(foreign)==digest
old=read(lab/'results/reference.json');new=read(reference)
for key in old:
    if key!='code_sha256':assert old[key]==new[key],key
assert all(sha(ROOT/p['path'])==p['sha256'] for p in before['preserved_results'])
freeze=read(ROOT/'research/reading/llama-family-freeze.json')
assert all(sha(ROOT/f['path'])==f['sha256'] for f in freeze['files'])
lab45_before=read(ROOT/'labs/45-llama-supervision/results/reference-v2.json')['code_sha256']
assert all(sha(ROOT/'labs/45-llama-supervision'/name)==h for name,h in lab45_before.items())
counts={k:{field:v[field] for field in ['router_parameters','all_expert_parameters','resident_parameters','used_parameter_set_per_token','conditional_resident_weight_bytes','actual_weight_tensor_bytes']}
        for k,v in new['parameter_resources'].items() if isinstance(v,dict)}
result={'checks':checks,'archive_exact':True,'old_results_unchanged':True,'freeze_unchanged':True,
        'lab45_algorithm_unchanged':True,'all_previous_lab46_observation_fields_equal':True,
        'foreign_cwd_full_bytes_equal':True,'overwrite_refused_and_unchanged':True,
        'reference_v2':str(reference.relative_to(ROOT)),'reference_v2_sha256':sha(reference),
        'parameter_counts':counts,
        'scope':'CPU mechanism and weight counts only, not a model run, FLOPs or process memory benchmark.'}
(OUT/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
