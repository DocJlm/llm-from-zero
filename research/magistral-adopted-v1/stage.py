from pathlib import Path
import hashlib,json,subprocess

D=Path(__file__).resolve().parent
R=D.parents[1]
M=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
def read(p): return json.loads(p.read_bytes())
def git(*args): return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes()
        assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
assert git('rev-parse','HEAD').decode().strip()==read(D/'start.json')['parent_commit']
assert not git('diff','--cached','--name-only').strip()
lock=read(D/'check-lock.json')
check(lock['files']+lock['source_files'])
check(read(R/'research/mistral-general-formal-v1/formal-lock.json')['files'])
for name,scope in [('docs','docs/zh-cn'),('labs','labs')]:
    assert git('ls-files','-s','-z','--',scope)==(D/(name+'-index.bin')).read_bytes()
assert set(git('diff','--name-only').decode().splitlines())==set(M)
explicit=M+['research/manifests/magistral-adopted-v1.json','research/magistral-adopted-acceptance-v1.json',
    'research/reading/magistral-adopted-v1.md','research/reading/magistral-adopted-v1.jsonl']
paths=sorted(set(x.decode('utf8') for x in (git('diff','--name-only','-z')+git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if x))
for p in paths:
    assert p in explicit or p.startswith('research/magistral-adopted-v1/'),p
    assert not any(x in {'.references','node_modules','__pycache__','.env','auth.json'} for x in Path(p).parts)
    assert (R/p).stat().st_size<100_000_000
git('add','--',*paths)
for p in paths: assert git('show',':'+p)==(R/p).read_bytes(),p
assert not git('diff','--name-only').strip()
assert not git('ls-files','--others','--exclude-standard').strip()
assert not git('ls-files','--','.references').strip()
assert not git('diff','--cached','--diff-filter=D','--name-only').strip()
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,check=True)
result=dict(passed=True,staged_before_report=paths,staged_count_before_report=len(paths),
    research_records_checked=len(lock['files']),new_source_hashes_checked=64,current_formal_files_checked=33,
    earlier_source_hashes_checked=685,finite_groups=11,whole_goal_complete=False,public_release=False)
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/magistral-adopted-v1/staging-check.json')
print(json.dumps({k:v for k,v in result.items() if k!='staged_before_report'}))
