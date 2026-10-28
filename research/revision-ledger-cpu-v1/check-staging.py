from pathlib import Path
import datetime
import hashlib
import json
import subprocess

D = Path(__file__).resolve().parent
R = D.parents[1]
N = D.name


def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=R)


def read(p):
    return json.loads(p.read_bytes())


lock = read(D / 'check-lock.json')
for item in lock['files'] + lock['lab_files']:
    data = (R / item['path']).read_bytes()
    assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256'], item['path']
seal = read(D / 'seal-v1.status.json')
assert seal['exit_code'] == 0
assert hashlib.sha256((R / seal['script']).read_bytes()).hexdigest() == seal['script_sha256']
assert git('rev-parse', 'HEAD').decode().strip() == read(D / 'start.json')['parent_commit']
assert not git('diff', '--name-only').strip()
allowed_files = {
    'HANDOFF.md', 'research/first-edition-remaining-20261021.md',
    'research/implementation-log.md', 'research/model-source-inbox.json',
    f'research/manifests/{N}.json', f'research/reading/{N}.md',
    f'research/reading/{N}.jsonl', 'research/revision-ledger-cpu-acceptance-v1.json',
}
paths = [x.decode('utf8') for x in git('diff', '--cached', '--name-only', '-z').split(b'\0') if x]
assert paths
for path in paths:
    assert path in allowed_files or path.startswith(f'research/{N}/') or path.startswith('labs/162-revision-ledger/'), path
    components = Path(path).parts
    assert not any(x in {'.references', 'node_modules', '__pycache__', '.venv-resolution', 'auth.json', '.env'} for x in components), path
    if path.endswith('.zip'):
        assert path == f'research/{N}/package-v1/revision-ledger-v1.zip'
    data = (R / path).read_bytes()
    assert len(data) < 100_000_000, path
    assert git('show', ':' + path) == data, path
assert not git('diff', '--cached', '--diff-filter=D', '--name-only').strip()
docs = git('ls-files', '-s', '-z', '--', 'docs/zh-cn')
assert docs == (D / 'docs-index.bin').read_bytes()
labs = git('ls-files', '-s', '-z', '--', 'labs')
entries = [x for x in labs.split(b'\0') if x]
new_lab = [x for x in entries if x.split(b'\t', 1)[1].startswith(b'labs/162-revision-ledger/')]
old_lab = [x for x in entries if x not in new_lab]
assert len(new_lab) == 20 and len(entries) == 67218
assert b'\0'.join(old_lab) + b'\0' == (D / 'labs-index.bin').read_bytes()
assert set(x.split(b'\t', 1)[1].decode() for x in new_lab) == {x['path'] for x in lock['lab_files']}
assert not git('ls-files', '--', '.references').strip()
untracked = [x.decode() for x in git('ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if x]
assert not untracked, untracked
subprocess.run(['git', '-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check'], cwd=R, check=True)
result = {
    'passed': True, 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'staged_paths_before_this_report': paths, 'staged_path_count_before_this_report': len(paths),
    'research_and_maintenance_locks_verified': len(lock['files']), 'lab_locks_verified': len(lock['lab_files']),
    'old_docs_index_byte_equal': True, 'old_Lab_index_byte_equal_after_removing_new_lab': True,
    'Lab_index_records': len(entries), 'staged_blobs_equal_worktree': True,
    'upstream_snapshots_tracked': False, 'all_staged_files_below_100000000_bytes': True,
    'byte_preserving_maintenance_verified_by_seal': True,
    'note': 'This report is generated after the inspected staging set; stage this report next, without changing already checked files.',
}
with (D / 'staging-check.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({k: v for k, v in result.items() if k != 'staged_paths_before_this_report'}))
