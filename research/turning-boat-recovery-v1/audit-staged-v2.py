from pathlib import Path
import hashlib, io, json, subprocess
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
def git(*args): return subprocess.check_output(['git', *args], cwd=R)
names = git('diff', '--cached', '--name-only', '-z').decode().strip('\0').split('\0')
allowed = {'HANDOFF.md', '.gitignore', 'research/implementation-log.md', 'research/model-source-inbox.json',
           'research/first-edition-remaining-20261021.md', 'research/reading/turning-boat-recovery-v1.md',
           'research/reading/turning-boat-recovery-files-v1.jsonl', 'research/manifests/turning-boat-recovery-v1.json',
           'research/turning-boat-recovery-acceptance-v1.json'}
lab_expected = {r['path']: r for r in json.loads((D/'lab-file-index.json').read_bytes())}
old_lab = {r['path']: r for r in json.loads((R/'research/turning-boat-core-v1/lab-file-index.json').read_bytes())}
new_or_changed = {p for p, r in lab_expected.items() if p not in old_lab or r != old_lab[p]}
stream = io.BytesIO(subprocess.run(['git', 'cat-file', '--batch'], cwd=R,
                                 input=''.join(':'+n+'\n' for n in names).encode(), stdout=subprocess.PIPE, check=True).stdout)
rows, seen = [], set()
for name in names:
    assert name in allowed or name.startswith(('research/turning-boat-recovery-v1/', 'labs/152-turning-boat/')), name
    header = stream.readline().decode().split()
    assert header[1] == 'blob'
    raw = stream.read(int(header[2]))
    assert stream.read(1) == b'\n' and raw == (R/name).read_bytes(), name
    assert Path(name).suffix in ['.py', '.md', '.json', '.jsonl', '.log', '.png', '.gif'] or name in {'.gitignore', 'research/turning-boat-recovery-v1/before/.gitignore'}, name
    assert '.pt' not in Path(name).name, name
    row = {'path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    rows.append(row)
    if name.startswith('labs/152-turning-boat/'):
        assert row == lab_expected[name]
        seen.add(name)
assert seen == new_or_changed and not stream.read()
assert not git('diff', '--name-only')
subprocess.run(['git', '-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check', '--', '.',
                ':(exclude)research/turning-boat-recovery-v1/before/**',
                ':(exclude)research/turning-boat-recovery-v1/*.log',
                ':(exclude)labs/152-turning-boat/runtime-results/**/*.log'], cwd=R, check=True)
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code'] == 0
accept = json.loads((R/'research/turning-boat-recovery-acceptance-v1.json').read_bytes())
for row in list(accept['evidence'].values())+[accept['preservation'], accept['maintenance']]:
    assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest() == row['sha256']
report = {'passed': True, 'checked_files': len(rows), 'checked_bytes': sum(r['bytes'] for r in rows),
          'Lab152_new_or_changed_files_verified': len(seen), 'index_equals_worktree': True,
          'only_intended_paths_staged': True, 'authored_whitespace_passed': True, 'tensor_containers_staged': 0,
          'files': rows, 'note': 'The audit outputs are appended after this check; verify their blobs and an empty unstaged/untracked set before committing.'}
with (D/'staged-audit.json').open('x', encoding='utf8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
    f.write('\n')
print({k: report[k] for k in ['passed', 'checked_files', 'checked_bytes', 'Lab152_new_or_changed_files_verified', 'index_equals_worktree']})
