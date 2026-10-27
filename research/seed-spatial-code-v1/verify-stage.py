from pathlib import Path
import ast, hashlib, json, subprocess
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
def read(p):
    return json.loads(p.read_bytes())
def git(*args):
    return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)
start=read(D/'start.json')
assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert read(D/'seal-v1.status.json')['exit_code']==0
locked=read(D/'check-lock.json')['files']
for row in locked:
    data=(R/row['path']).read_bytes()
    assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'],row['path']
    assert git('show',':'+row['path'])==data,row['path']
top=set(start['before_files'])|{f'research/reading/{N}.md',f'research/reading/{N}.jsonl',
    f'research/manifests/{N}.json','research/seed-spatial-code-acceptance-v1.json'}
staged=git('diff','--cached','--name-only','-z').decode().split('\0')[:-1]
assert all(x in top or x.startswith(f'research/{N}/') for x in staged)
expected=top|{p.relative_to(R).as_posix() for p in D.rglob('*') if p.is_file()}
deferred={f'research/{N}/'+s for s in ['stage-v1.log','stage-v1.status.json','staging-check.json']}
assert set(staged)==expected-deferred,sorted(set(staged)^(expected-deferred))
assert not git('diff','--name-only').strip()
assert not git('diff','--cached','--diff-filter=D','--name-only').strip()
assert not git('ls-files','--','.references').strip()
for label,root in [('docs','docs/zh-cn'),('lab154','labs/154-star-surface'),('lab155','labs/155-doorway-world')]:
    assert git('ls-files','-s','-z','--',root)==(D/(label+'-index.bin')).read_bytes()
assert not git('diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json').strip()
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf8'),filename=str(p))
for p in [R/s for s in staged if s.endswith('.json')]:
    read(p)
for p in [R/s for s in staged if s.endswith('.jsonl')]:
    for line in p.read_text('utf8').splitlines():json.loads(line)
whitespace=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',
    'diff','--cached','--check'],cwd=R,capture_output=True)
assert whitespace.returncode==0,(whitespace.stdout+whitespace.stderr).decode()
out={'passed':True,'parent_commit':start['parent_commit'],'staged_files_at_check':len(staged),
     'staged_files':staged,'sealed_files_verified':len(locked),'deferred_observations':sorted(deferred),
     'all_whitespace_clean':True,'whitespace_exclusions':[], 'protected_indexes':start['protected_indexes'],
     'formal_site_Labs_tests_dependencies_unchanged':True,'source_snapshots_staged':False,
     'whole_goal_complete':False}
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='staged_files'}))
