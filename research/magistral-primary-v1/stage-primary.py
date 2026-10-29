from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_bytes())
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
summary=read(D/'summary.json');assert git('rev-parse','HEAD').decode().strip()==summary['parent_commit']
assert not git('diff','--cached','--name-only').strip()
lock=read(D/'check-lock.json')
for x in lock['files']+lock['source_files']:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
formal=read(R/'research/mistral-general-formal-v1/formal-lock.json')['files']
for x in formal:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
assert set(git('diff','--name-only').decode().splitlines())==set(maintenance)
explicit=maintenance+['research/manifests/magistral-primary-v1.json','research/magistral-primary-acceptance-v1.json','research/reading/magistral-primary-v1.md','research/reading/magistral-primary-v1-visual.jsonl']
paths=sorted(set(x.decode('utf8') for x in (git('diff','--name-only','-z')+git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if x))
for p in paths:
 assert p in explicit or p.startswith('research/magistral-primary-v1/'),p
 assert (R/p).stat().st_size<100_000_000
 assert not any(x in {'.references','node_modules','__pycache__','.env','auth.json'} for x in Path(p).parts)
git('add','--',*paths)
for p in paths:assert git('show',':'+p)==(R/p).read_bytes(),p
assert not git('diff','--name-only').strip() and not git('ls-files','--others','--exclude-standard').strip()
assert not git('ls-files','--','.references').strip() and not git('diff','--cached','--diff-filter=D','--name-only').strip()
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,check=True)
result={'passed':True,'staged_before_report':paths,'staged_count_before_report':len(paths),'research_records_checked':len(lock['files']),'source_snapshot_hashes_checked':len(lock['source_files']),'general_formal_files_checked':len(formal),'full_report_credit':1,'finite_groups':9,'public_release':False,'whole_goal_complete':False}
with (D/'staging-primary-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/magistral-primary-v1/staging-primary-check.json')
print(json.dumps({k:v for k,v in result.items() if k!='staged_before_report'}))
