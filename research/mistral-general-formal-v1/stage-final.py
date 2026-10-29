from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_bytes())
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()=='b705f82bcc5bacadbf195a52c8356ef2d6ac5067'
assert not git('diff','--cached','--name-only').strip()
assert read(D/'seal-final-v1.status.json')['exit_code']==0
lock=read(D/'check-lock.json');formal=read(D/'formal-lock.json')
for x in lock['files']+formal['files']+formal['production_screenshots']+formal['final_evidence']:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
start=read(D/'start.json');assert set(git('diff','--name-only').decode().splitlines())==set(start['maintenance'])
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
explicit=start['maintenance']+['research/manifests/mistral-general-formal-v1.json','research/mistral-general-formal-acceptance-v1.json','research/reading/mistral-general-formal-v1.md']
prefixes=['research/mistral-general-formal-v1/','output/playwright/mistral-general-formal-v1/production-v3/']
allpaths=sorted(set(x.decode('utf8') for x in (git('diff','--name-only','-z')+git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if x))
selected=[];deferred=[]
for p in allpaths:
 if p in explicit or any(p.startswith(prefix) for prefix in prefixes):selected.append(p)
 else:
  assert p.startswith('research/magistral-primary-v1/') or p=='research/reading/magistral-primary-v1-visual.jsonl',p
  deferred.append(p)
for p in selected:
 assert (R/p).stat().st_size<100_000_000
 assert not any(x in {'.references','node_modules','__pycache__','.env','auth.json'} for x in Path(p).parts)
git('add','--',*selected)
for p in selected:assert git('show',':'+p)==(R/p).read_bytes(),p
assert not git('diff','--name-only').strip() and not git('diff','--cached','--diff-filter=D','--name-only').strip()
assert not git('ls-files','--','.references').strip()
r=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,capture_output=True)
(D/'staged-final-whitespace.log').write_bytes(r.stdout+r.stderr)
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/mistral-general-formal-v1/*.log'],cwd=R,check=True)
result={'passed':True,'staged_before_report':selected,'staged_count_before_report':len(selected),'preserved_parallel_research':deferred,'research_lock_records':len(lock['files']),'formal_lock_files':len(formal['files']),'final_screenshot_locks':len(formal['production_screenshots']),'Lab_index_unchanged':67218,'raw_log_whitespace_check_exit_code':r.returncode,'bounded_formal_acceptance':True,'whole_goal_complete':False}
with (D/'staging-final-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/mistral-general-formal-v1/staged-final-whitespace.log','research/mistral-general-formal-v1/staging-final-check.json')
print(json.dumps({k:v for k,v in result.items() if k not in {'staged_before_report','preserved_parallel_research'}}))
