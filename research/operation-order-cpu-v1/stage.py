from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_bytes())
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
start=read(D/'start.json');M=start['before_files'];assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','--cached','--name-only').strip()
lock=read(D/'check-lock.json');check(lock['files']+lock['lab_files'])
check(read(R/'research/mistral-general-formal-v1/formal-lock.json')['files'])
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
assert git('ls-files','-s','-z','--','docs/zh-cn')==(D/'docs-index.bin').read_bytes()
assert set(git('diff','--name-only').decode().splitlines())==set(M)
explicit=M+['research/manifests/operation-order-cpu-v1.json','research/operation-order-cpu-acceptance-v1.json','research/reading/operation-order-cpu-v1.md']
paths=sorted(set(x.decode('utf8') for x in (git('diff','--name-only','-z')+git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if x))
for p in paths:
    assert p in explicit or p.startswith(('research/operation-order-cpu-v1/','labs/163-operation-order/')),p
    assert not any(x in {'.references','node_modules','__pycache__','.env','auth.json'} for x in Path(p).parts)
    assert (R/p).stat().st_size<100_000_000
git('add','--',*paths)
for p in paths:assert git('show',':'+p)==(R/p).read_bytes(),p
old={x for x in (D/'labs-index.bin').read_bytes().split(b'\0') if x}
new={x for x in git('ls-files','-s','-z','--','labs').split(b'\0') if x}
assert len(old)==67218 and len(new)==67241 and old<=new and len(new-old)==23
assert {x.split(b'\t',1)[1].decode() for x in new-old}=={x['path'] for x in lock['lab_files']}
assert git('ls-files','-s','-z','--','docs/zh-cn')==(D/'docs-index.bin').read_bytes()
assert not git('diff','--name-only').strip() and not git('ls-files','--others','--exclude-standard').strip()
assert not git('ls-files','--','.references').strip() and not git('diff','--cached','--diff-filter=D','--name-only').strip()
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,check=True)
result=dict(passed=True,staged_paths_before_report=paths,staged_count_before_report=len(paths),
    protected_research_records=len(lock['files']),lab_files=23,formal_files=33,upstream_source_hashes_checked=749,
    old_Lab_index_preserved=67218,new_Lab_index=67241,final_tests=10,negative_controls=4,whole_goal_complete=False,public_release=False)
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/operation-order-cpu-v1/staging-check.json')
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_report'}))
