from pathlib import Path
import hashlib
import json
import subprocess
import sys

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(['git', *args], cwd=R)


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def outside_minimax(p):
    s = p.read_bytes().decode()
    start = s.rfind('{', 0, s.index('"family": "MiniMax"'))
    _, length = json.JSONDecoder().raw_decode(s[start:])
    return s[:start], s[start + length:]


scope = ['HANDOFF.md', 'research/implementation-log.md', 'research/model-source-inbox.json', 'research/first-edition-remaining-20261021.md', 'labs/141-av-layout', 'research/av-layout-lab-v1', 'research/reading/av-layout-lab-v1.md', 'research/reading/av-layout-lab-files-v1.jsonl', 'research/manifests/av-layout-lab-v1.json', 'research/av-layout-lab-acceptance-v1.json']
proof = D / 'index-proof.json'
assert not proof.exists() or '--refresh' in sys.argv
accept = read(R / 'research/av-layout-lab-acceptance-v1.json')
assert read(D / 'finalize-v1.status.json')['exit_code'] == 0
for row in read(D / 'cache-file-index.json') + read(D / 'lab-file-index.json') + accept['drafts']:
    assert sha(R / row['path']) == row['sha256']
assert sha(R / accept['package']['path']) == accept['package']['sha256']
for row in read(D / 'source-reading.json'):
    lines = (R / row['path']).read_text(encoding='utf8').splitlines()
    assert all(1 <= a <= b <= len(lines) for a, b in row['line_ranges'])
old = (D / 'before/HANDOFF.md').read_bytes()
new = (R / 'HANDOFF.md').read_bytes()
first_lf = old.index(b'\n') + 1
assert new[:first_lf] == old[:first_lf] and new.endswith(old[first_lf:])
assert hashlib.sha256(new[-12558:]).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R / 'research/implementation-log.md').read_bytes().startswith((D / 'before/research/implementation-log.md').read_bytes())
assert outside_minimax(R / 'research/model-source-inbox.json') == outside_minimax(D / 'before/research/model-source-inbox.json')
old = (D / 'before/research/first-edition-remaining-20261021.md').read_bytes()
new = (R / 'research/first-edition-remaining-20261021.md').read_bytes()
i = old.index(b'\n') + 1
assert new[:i] == old[:i] and new.endswith(old[i:])
assert not git('diff', 'HEAD', '--name-only', '--', 'docs', 'tests').strip()
lab_changes = [n.decode() for n in git('diff', 'HEAD', '--name-only', '-z', '--', 'labs').split(b'\0') if n]
assert all(n.startswith('labs/141-av-layout/') for n in lab_changes)
git('-c', 'core.autocrlf=false', 'add', '--', *scope)
names = [x.decode() for x in git('diff', '--cached', read(D / 'start.json')['parent_commit'], '--name-only', '-z').split(b'\0') if x]
self_excluded = [proof.relative_to(R).as_posix(), (D / 'index-whitespace.log').relative_to(R).as_posix()]
names = [n for n in names if n not in self_excluded]
assert all(any(n == p or n.startswith(p + '/') for p in scope) for n in names)
assert not any(n.startswith(('.references/', '.venv', 'node_modules/', 'docs/.vitepress/dist/')) or n.endswith(('.pt', '.pth', '.pyc', '.safetensors')) for n in names)
index = {}
for block in git('ls-files', '-s', '-z').split(b'\0'):
    if not block:
        continue
    meta, name = block.split(b'\t', 1)
    _, oid, stage = meta.decode().split()
    if name.decode() in names:
        assert stage == '0'
        index[name.decode()] = oid
rows = []
for name in names:
    raw = (R / name).read_bytes()
    oid = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    assert oid == index[name], name
    rows.append({'path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob_sha1': oid})
excluded = [p for p in names if '/before/' in p or p.endswith(('.log', '.stdout', '.stderr'))]
checked = [p for p in names if p not in excluded]
res = subprocess.run(['git', '-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol', 'diff', '--cached', '--check', '--', *checked], cwd=R, capture_output=True)
(D / 'index-whitespace.log').write_bytes(res.stdout + res.stderr)
assert res.returncode == 0, (res.stdout + res.stderr).decode(errors='replace')
data = {'parent_commit': read(D / 'start.json')['parent_commit'], 'files_before_proof': len(rows), 'bytes_before_proof': sum(x['bytes'] for x in rows), 'index_sha1_matches_disk_bytes': True, 'one_index_enumeration': True, 'new_cache_files_verified': 1, 'old_cache_files_verified_by_finalize': 1023, 'original_Lab140_files_verified': 36, 'old_formal_source_files_verified': 53, 'lab141_files_verified': 166, 'no_upstream_dependencies_weights_staged': True, 'proof_and_log_excluded_from_own_manifest': True, 'whitespace_excluded_paths': excluded, 'whitespace_exclusion_reason': 'Byte-preserved historical snapshots and raw command output only.', 'files': rows}
proof.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
git('-c', 'core.autocrlf=false', 'add', '--', *self_excluded)
assert not git('diff', '--name-only').strip()
assert not git('ls-files', '--others', '--exclude-standard').strip()
print(json.dumps({k: data[k] for k in ['files_before_proof', 'bytes_before_proof', 'index_sha1_matches_disk_bytes']}))
