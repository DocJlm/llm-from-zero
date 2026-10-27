"""Stage this batch's explicit paths and verify locked artifacts against disk."""
from pathlib import Path
import hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name

def git(*args, check=True):
    return subprocess.run(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-c', 'core.quotePath=false',
                           *args], cwd=R, capture_output=True, check=check)

def read(p):
    return json.loads(p.read_bytes())

lock = read(D/'formal-lock.json')
locked = lock['files'] + lock['screenshots'] + lock['evidence_files'] + lock['maintenance_files']
for row in locked:
    b = (R/row['path']).read_bytes()
    assert len(b) == row['bytes'] and hashlib.sha256(b).hexdigest() == row['sha256'], row['path']
assert read(D/'seal-v1.status.json')['exit_code'] == 0
assert git('rev-parse', 'HEAD').stdout.decode().strip() == read(D/'start.json')['parent_commit']
assert not git('diff', '--cached', '--name-only').stdout.strip()
directories = ['research/'+N, 'output/playwright/'+N]
files = sorted({x['path'] for x in lock['files'] + lock['maintenance_files']} | {
    'research/reading/'+N+'.md', 'research/manifests/'+N+'.json', 'research/seed-spatial-formal-acceptance-v1.json'})
git('add', '--', *directories, *files)
paths = git('diff', '--cached', '--name-only', '-z').stdout.decode().strip('\0').split('\0')
assert all(p in files or any(p.startswith(d+'/') for d in directories) for p in paths)
assert not git('ls-files', '--', '.references').stdout.strip()
for p in paths:
    assert not any(part in {'.references', 'node_modules', '__pycache__', '.git'} or part.startswith('.venv') for part in Path(p).parts), p
    assert Path(p).name.lower() not in {'auth.json', '.env', 'id_rsa', 'id_ed25519', 'credentials.json'}, p
    assert (R/p).stat().st_size < 50*1024*1024, p

def parse_index(data):
    out = {}
    for item in data.split(b'\0'):
        if item:
            spec, path = item.split(b'\t', 1)
            out[path.decode()] = spec.decode()
    return out

before = parse_index((D/'old-lab-index.bin').read_bytes())
after = parse_index(git('ls-files', '-s', '-z', '--', 'labs/154-star-surface', 'labs/155-doorway-world').stdout)
readmes = {'labs/154-star-surface/README.md', 'labs/155-doorway-world/README.md'}
assert len(before) == 6381
assert all(after.get(p) == v for p, v in before.items() if p not in readmes)
new_labs = sorted(set(after)-set(before))
assert len(new_labs) == 16 and all(p.startswith('labs/155-doorway-world/seed-spatial-v1/') for p in new_labs)
check = git('-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',
            'diff', '--cached', '--check', check=False)
with (D/'staged-whitespace.log').open('xb') as f:
    f.write(check.stdout+check.stderr)
out = {'explicit_scope_passed': True, 'locked_records_rehashed': len(locked),
       'staged_paths_before_stage_observations': len(paths), 'new_Lab_files': new_labs,
       'old_Lab_records_exact_except_two_append_only_READMEs': 6379,
       'source_snapshots_tracked': False, 'whitespace_exit_code': check.returncode,
       'whitespace_log': 'staged-whitespace.log', 'staged_paths': paths}
with (D/'staging-check.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k not in {'staged_paths', 'new_Lab_files'}}))
