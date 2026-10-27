from pathlib import Path
import ast,datetime,hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='49ffe5cd0eb97ca66a21cd5e7debe5785b35ac94'
REPORT='research/table-reader-font-v1/staging-check.json'
def read(p):return json.loads(p.read_bytes())
FONT=read(D/'font-edits-v2.json')['changed_files']
OWNED=FONT+['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','research/table-reader-font-v1/','output/playwright/table-reader-font-v1/','research/reading/table-reader-font-v1.md','research/table-reader-font-acceptance-v1.json']
def git(*args,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R,capture_output=True,check=check)
def names(raw):return [x.decode('utf8') for x in raw.split(b'\0') if x]
def owned(p):return any(p.startswith(q) if q.endswith('/') else p==q for q in OWNED)
def identity(x):
    b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
assert git('rev-parse','HEAD').stdout.decode().strip()==BASE
assert not git('diff','--cached','--name-only').stdout.strip()
assert not git('ls-files','.references').stdout.strip()
changed=set(names(git('diff','--name-only','-z').stdout));untracked=set(names(git('ls-files','--others','--exclude-standard','-z').stdout))
assert changed==set(FONT+['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']),sorted(changed)
assert all(owned(p) for p in changed|untracked),sorted(p for p in changed|untracked if not owned(p))
for root,label,count in [('docs/zh-cn','docs-zh-cn',412),('labs','labs',67138)]:
    b=git('ls-files','-s','-z','--',root).stdout;assert b==(D/(label+'-index.bin')).read_bytes() and len(b.split(b'\0'))-1==count
    assert not git('diff','HEAD','--name-only','--',root).stdout.strip()
lock=read(D/'formal-lock.json')
for key in ['files','screenshots','evidence_files']:
    for x in lock[key]:identity(x)
for x in read(D/'maintenance-check.json')['files']:identity(x)
old=read(R/'research/seed-audio-formal-v1/formal-lock.json')
assert len(old['files'])==40
for x in old['files']:identity(x)
assert read(D/'final-evidence.json')['current_DOM_table_font_gate_passed'] and not read(D/'final-evidence.json')['whole_goal_complete']
assert not git('diff','HEAD','--name-only','--','package.json','package-lock.json','docs/public','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js').stdout.strip()
before_count=0;evidence_exceptions=[]
for p in sorted((D/'before').rglob('*')):
    if p.is_file():
        rel=p.relative_to(D/'before').as_posix();assert p.read_bytes()==git('show',f'{BASE}:{rel}').stdout,rel
        evidence_exceptions.append(p.relative_to(R).as_posix());before_count+=1
assert before_count==223
# Original superseded source snapshots and raw logs retain source whitespace byte-for-byte.
evidence_exceptions += [p.relative_to(R).as_posix() for p in sorted((D/'initial-patch').rglob('*')) if p.is_file()]
evidence_exceptions += [p.relative_to(R).as_posix() for p in sorted(D.rglob('*.log'))]
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
for p in D.glob('*.json'):read(p)
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
remote=subprocess.run(['gh','api','repos/DocJlm/llm-from-zero','--jq','{private: .private, has_pages: .has_pages, default_branch: .default_branch}'],cwd=R,env=env,capture_output=True,check=True)
repo=json.loads(remote.stdout);assert repo=={'private':True,'has_pages':False,'default_branch':'main'}
git('add','--',*OWNED)
staged=names(git('diff','--cached','--name-only','-z').stdout);assert all(owned(p) for p in staged)
assert not any(p.startswith(('.references/','node_modules/','.venv')) or p.endswith(('.pt','.pth','.safetensors','auth.json')) for p in staged)
largest=sorted([{'path':p,'bytes':(R/p).stat().st_size} for p in staged],key=lambda x:x['bytes'],reverse=True)[:10];assert largest[0]['bytes']<50*1024*1024
args=['-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check'];initial=git(*args,check=False);assert initial.returncode in (0,2)
exceptions=[]
if initial.returncode:
    offending=set(re.findall(r'^([^\r\n]+?):\d+:',initial.stdout.decode('utf8','replace'),re.M));assert offending and offending<=set(evidence_exceptions),sorted(offending-set(evidence_exceptions))
    exceptions=sorted(offending);final=git(*args,'--','.',*[':(exclude)'+p for p in exceptions],check=False);assert final.returncode==0,(final.stdout+final.stderr).decode('utf8','replace')
report={'passed':True,'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'baseline':BASE,'repository':repo,'style_files':39,'locked_files':len(lock['files']),'locked_screenshots':len(lock['screenshots']),'locked_evidence_files':len(lock['evidence_files']),'before_copies_equal_committed_originals':before_count,'old_audio_formal_files_exact':40,'protected_markdown_index_records':412,'protected_lab_index_records':67138,'whitespace_full_scope_exit':initial.returncode,'whitespace_full_scope_output':initial.stdout.decode('utf8','replace'),'exact_evidence_paths_excluded_from_whitespace_only':exceptions,'all_other_staged_whitespace_passed':True,'allowed_paths':OWNED,'staged_paths':sorted(set(staged+[REPORT])),'largest_files':largest,'source_snapshots_staged':False,'public_release':False,'whole_goal_complete':False}
with (R/REPORT).open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',REPORT)
assert not git('diff','--name-only').stdout.strip()
assert not git('ls-files','--others','--exclude-standard').stdout.strip()
assert set(names(git('diff','--cached','--name-only','-z').stdout))==set(report['staged_paths'])
print(json.dumps({'passed':True,'staged_files':len(report['staged_paths']),'repository':repo,'whitespace_evidence_exceptions':exceptions},ensure_ascii=False))
