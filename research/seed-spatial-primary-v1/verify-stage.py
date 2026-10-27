"""Check the exact staged scope, sealed bytes and preserved index records before commit."""
from pathlib import Path
import ast, hashlib, json, re, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name

def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=R)

def read(p):
    return json.loads(p.read_bytes())

baseline = read(D / 'start.json')['parent_commit']
assert git('rev-parse', 'HEAD').decode().strip() == baseline
for x in read(D / 'check-lock.json')['files']:
    b = (R / x['path']).read_bytes()
    assert len(b) == x['bytes'] and hashlib.sha256(b).hexdigest() == x['sha256'], x['path']
    assert git('show', ':' + x['path']) == b, x['path']
top = set(read(D / 'start.json')['before_files']) | {
    f'research/reading/{N}.md', f'research/reading/{N}.jsonl',
    f'research/manifests/{N}.json', 'research/seed-spatial-primary-acceptance-v1.json'}
staged = git('diff', '--cached', '--name-only', '-z').decode().split('\0')[:-1]
assert all(p in top or p.startswith(f'research/{N}/') for p in staged)
expected = top | {p.relative_to(R).as_posix() for p in D.rglob('*') if p.is_file()}
# Running command output and the result being written by this script are staged immediately after it exits.
deferred = {f'research/{N}/' + n for n in ['stage-v2.log', 'stage-v2.status.json', 'staging-check.json']}
assert set(staged) == expected - deferred, sorted((expected - deferred) ^ set(staged))
assert not git('diff', '--name-only').strip()
assert not git('ls-files', '--', '.references').strip()
assert git('diff', '--cached', '--diff-filter=D', '--name-only') == b''
index_checks = []
for label, root in [('docs', 'docs/zh-cn'), ('lab154', 'labs/154-star-surface'), ('lab155', 'labs/155-doorway-world')]:
    before = (D / (label + '-index.bin')).read_bytes().split(b'\0')[:-1]
    after = git('ls-files', '-s', '-z', '--', root).split(b'\0')[:-1]
    if label == 'docs':
        assert before == after
        preserved = len(before)
    else:
        name = (root + '/README.md').encode()
        keep = lambda rows: [x for x in rows if x.split(b'\t', 1)[1] != name]
        assert keep(before) == keep(after)
        assert len(before) == len(after)
        preserved = len(keep(before))
    index_checks.append({'root': root, 'preserved_records': preserved})
assert sum(x['preserved_records'] for x in index_checks[1:]) == 6379
for rel in ['labs/154-star-surface/README.md', 'labs/155-doorway-world/README.md']:
    for target in re.findall(r'\]\(([^)]+)\)', (R / rel).read_text('utf8')):
        if target.startswith(('https://', 'http://', '#')):
            continue
        assert ((R / rel).parent / target.split('#', 1)[0]).is_file(), (rel, target)
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf8'), filename=str(p))
json_files = [R / p for p in staged if p.endswith('.json')]
for p in json_files:
    read(p)
check = subprocess.run(['git', '-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',
                        'diff', '--cached', '--check'], cwd=R, capture_output=True)
assert check.returncode == 0 and not check.stdout and not check.stderr
out = {'passed': True, 'parent_commit': baseline, 'staged_files_at_check': len(staged),
       'staged_files': staged, 'sealed_files_verified': len(read(D / 'check-lock.json')['files']),
       'indexes': index_checks, 'staged_json_files_parsed': len(json_files),
       'all_staged_whitespace_clean': True, 'whitespace_exclusions': [],
       'README_local_links_exist': True, 'README_external_links_not_fetched': True, 'source_snapshots_staged': False,
       'prior_staging_failure': 'v1 wrongly treated an existing HTTPS link as a local file; URL/local classification fixed, product content unchanged.',
       'deferred_observations': sorted(deferred), 'whole_goal_complete': False}
with (D / 'staging-check.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({k: v for k, v in out.items() if k != 'staged_files'}))
