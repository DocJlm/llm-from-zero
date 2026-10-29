from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def read(p):return json.loads(p.read_bytes())
start=read(D/'start.json');assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','--cached','--name-only').strip()
lock=read(D/'authoring-lock.json')
for x in lock['files']+lock['initial_browser_artifacts']:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
source=[x['path'] for x in read(D/'build-v2-source-snapshot.json')['files']]
explicit=source+start['maintenance']+['research/mistral-general-authoring-checkpoint-v1.json','research/reading/mistral-general-formal-v1-authoring.md']
prefixes=['research/mistral-general-formal-v1/','output/playwright/mistral-general-formal-v1/production-v1/']
paths=[x.decode('utf8') for x in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if x]
paths += [x.decode('utf8') for x in git('diff','--name-only','-z').split(b'\0') if x]
paths=sorted(set(paths));assert paths
for path in paths:
 assert path in explicit or any(path.startswith(p) for p in prefixes),path
 assert not any(x in {'.references','node_modules','__pycache__','.env','auth.json','.venv-resolution'} for x in Path(path).parts),path
 assert (R/path).stat().st_size<100_000_000,path
git('add','--',*paths)
assert not git('diff','--name-only').strip()
assert not git('ls-files','--others','--exclude-standard').strip()
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
assert not git('ls-files','--','.references').strip()
for path in paths:assert git('show',':'+path)==(R/path).read_bytes(),path
assert not git('diff','--cached','--diff-filter=D','--name-only').strip()
r=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,capture_output=True)
(D/'staged-authoring-whitespace.log').write_bytes(r.stdout+r.stderr)
if r.returncode:
 lines=(r.stdout+r.stderr).decode('utf8').splitlines()
 assert all('.log:' in x for x in lines if ': trailing whitespace.' in x or ': new blank line at EOF.' in x),lines
 subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/mistral-general-formal-v1/*.log'],cwd=R,check=True)
result={'passed':True,'source_snapshot_files':len(source),'lock_records_checked':len(lock['files']),'browser_artifact_locks_checked':len(lock['initial_browser_artifacts']),'staged_paths_before_report':paths,'staged_count_before_report':len(paths),'staged_blobs_byte_equal':True,'Lab_index_unchanged':67218,'source_snapshots_tracked':False,'raw_log_whitespace_check_exit_code':r.returncode,'formal_acceptance':False}
with (D/'staging-authoring-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/mistral-general-formal-v1/staged-authoring-whitespace.log','research/mistral-general-formal-v1/staging-authoring-check.json')
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_report'}))
