"""Verify and stage only this source-reading checkpoint."""
from pathlib import Path
import ast,datetime,hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='e7c09e5ab952fc151e576fbaa81792a483067097'
OWNED=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/seed-video-primary-v1/','research/manifests/seed-video-primary-v1.json','research/reading/seed-video-primary-v1.md',
 'research/reading/seed-video-primary-v1.jsonl','research/seed-video-primary-acceptance-v1.json']
REPORT=f'research/{N}/staging-check.json'
def git(*args,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R,capture_output=True,check=check)
def read(p):return json.loads(p.read_bytes())
def identity(row):
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
def owned(p):return any(p.startswith(q) if q.endswith('/') else p==q for q in OWNED)
def names(raw):return [x.decode('utf8') for x in raw.split(b'\0') if x]
assert git('rev-parse','HEAD').stdout.decode().strip()==BASE
assert not git('diff','--cached','--name-only').stdout.strip()
assert not git('diff','HEAD','--name-only','--','docs','labs').stdout.strip()
assert not git('ls-files','.references').stdout.strip()
changed=set(names(git('diff','--name-only','-z').stdout));untracked=set(names(git('ls-files','--others','--exclude-standard','-z').stdout))
assert all(owned(p) for p in changed|untracked),sorted(p for p in changed|untracked if not owned(p))
for row in read(D/'check-lock.json')['files']:identity(row)
for row in read(D/'maintenance-check.json')['files']:identity(row['file'])
for row in read(R/'research/seed-image-formal-v1/formal-lock.json')['files']:identity(row)
manifest=read(R/f'research/manifests/{N}.json')
for row in manifest['primary_sources']+manifest['derived_files']:identity(row)
assert len(manifest['primary_sources'])==14 and len(manifest['derived_files'])==178
assert read(D/'seal-v1.status.json')['exit_code']==0
assert (D/'reading-progress.jsonl').read_bytes()==(R/f'research/reading/{N}.jsonl').read_bytes()
assert len((D/'reading-progress.jsonl').read_text('utf8').splitlines())==46
assert len(list((R/'docs/zh-cn').rglob('*.md')))==401
evidence=[];before_count=0
for p in sorted((D/'before').rglob('*')):
    if p.is_file():
        rel=p.relative_to(D/'before').as_posix();assert p.read_bytes()==git('show',f'{BASE}:{rel}').stdout
        evidence.append(p.relative_to(R).as_posix());before_count+=1
assert before_count==4
evidence += [p.relative_to(R).as_posix() for p in D.glob('*.log')]
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
for p in D.rglob('*.json'):read(p)
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
remote=subprocess.run(['gh','api','repos/DocJlm/llm-from-zero','--jq','{private: .private, has_pages: .has_pages, default_branch: .default_branch}'],cwd=R,env=env,capture_output=True,check=True)
repo=json.loads(remote.stdout);assert repo=={'private':True,'has_pages':False,'default_branch':'main'}
git('add','--',*OWNED)
staged=names(git('diff','--cached','--name-only','-z').stdout);assert all(owned(p) for p in staged)
assert not any(p.startswith(('.references/','docs/','labs/')) for p in staged)
args=['-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check']
initial=git(*args,check=False);assert initial.returncode in (0,2);exceptions=[]
if initial.returncode:
    offending=set(re.findall(r'^([^\r\n]+?):\d+:',initial.stdout.decode('utf8','replace'),re.M))
    assert offending and offending<=set(evidence),sorted(offending-set(evidence));exceptions=sorted(offending)
    final=git(*args,'--','.',*[':(exclude)'+p for p in exceptions],check=False)
    assert final.returncode==0,(final.stdout+final.stderr).decode('utf8','replace')
report={'passed':True,'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'baseline':BASE,'repository':repo,
 'source_records_rehashed':192,'prior_formal_files_rehashed':38,'maintenance_hashes_match':True,'before_copies_equal_parent':4,'journal_mirror_exact':True,
 'journal_records':46,'formal_content':394,'navigation':7,'docs_labs_unchanged':True,'syntax_and_json_parse_passed':True,
 'whitespace_full_scope_exit':initial.returncode,'whitespace_full_scope_output':initial.stdout.decode('utf8','replace'),'exact_evidence_paths_excluded_from_whitespace_only':exceptions,
 'all_other_staged_whitespace_passed':True,'allowed_paths':OWNED,'staged_paths':sorted(set(staged+[REPORT])),'source_snapshots_staged':False,'public_release':False,'whole_goal_complete':False}
with (R/REPORT).open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',REPORT)
assert not git('diff','--name-only').stdout.strip()
assert not git('ls-files','--others','--exclude-standard').stdout.strip()
assert set(names(git('diff','--cached','--name-only','-z').stdout))==set(report['staged_paths'])
print(json.dumps({'passed':True,'staged_files':len(report['staged_paths']),'repository':repo,'evidence_exceptions':exceptions},ensure_ascii=False))
