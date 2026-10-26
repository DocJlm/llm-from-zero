"""Verify the bounded research checkpoint and stage only its owned paths."""
from pathlib import Path
import ast
import datetime
import hashlib
import json
import re
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
BASE = '7d8ad62315f84dcdd95e1394abdefc5913d01dc2'
OWNED = [
    'HANDOFF.md', 'research/first-edition-remaining-20261021.md',
    'research/implementation-log.md', 'research/model-source-inbox.json',
    'research/seed-image-primary-v1/',
    'research/manifests/seed-image-primary-v1.json',
    'research/reading/seed-image-primary-v1.md',
    'research/reading/seed-image-primary-v1.jsonl',
    'research/seed-image-primary-acceptance-v1.json',
]
REPORT = 'research/seed-image-primary-v1/staging-check.json'


def git(*args, check=True):
    return subprocess.run(
        ['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args],
        cwd=R, capture_output=True, check=check)


def data(path):
    return json.loads((R / path).read_bytes())


def identity(row):
    raw = (R / row['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
    assert len(raw) == row['bytes'], row['path']


def owned(path):
    return any(path.startswith(p) if p.endswith('/') else path == p for p in OWNED)


def nul_names(raw):
    return [x.decode('utf-8') for x in raw.split(b'\0') if x]


assert git('rev-parse', 'HEAD').stdout.decode().strip() == BASE
assert not git('diff', '--cached', '--name-only').stdout.strip()
assert not git('diff', 'HEAD', '--name-only', '--', 'docs', 'labs').stdout.strip()
assert not git('ls-files', '.references').stdout.strip()
changed = set(nul_names(git('diff', '--name-only', '-z').stdout))
untracked = set(nul_names(git('ls-files', '--others', '--exclude-standard', '-z').stdout))
assert all(owned(p) for p in changed | untracked), sorted(changed | untracked)

for row in data('research/seed-image-primary-v1/check-lock.json').values():
    identity(row)
for row in data('research/seed-image-primary-v1/maintenance-check.json')['files']:
    identity(row['file'])
for row in data('research/seed-vision-formal-v1/formal-lock-v2.json')['files']:
    identity(row)
manifest = data('research/manifests/seed-image-primary-v1.json')
for row in manifest['primary_sources'] + manifest['derived_files']:
    identity(row)
assert len(manifest['primary_sources']) == 20 and len(manifest['derived_files']) == 195
assert (D / 'reading-progress.jsonl').read_bytes() == (R / 'research/reading/seed-image-primary-v1.jsonl').read_bytes()
assert len((D / 'reading-progress.jsonl').read_text('utf-8').splitlines()) == 61
assert data('research/seed-image-primary-v1/seal-v1.status.json')['exit_code'] == 0
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 396

# Historical before-copies and original process logs are byte evidence.
evidence_exceptions = []
for path in sorted((D / 'before').rglob('*')):
    if path.is_file():
        rel = path.relative_to(D / 'before').as_posix()
        assert path.read_bytes() == git('show', f'{BASE}:{rel}').stdout
        evidence_exceptions.append(path.relative_to(R).as_posix())
evidence_exceptions += [p.relative_to(R).as_posix() for p in sorted(D.glob('*.log'))]
for path in D.glob('*.py'):
    ast.parse(path.read_text('utf-8'), filename=str(path))
for path in D.rglob('*.json'):
    json.loads(path.read_bytes())

envrepo = subprocess.run(
    ['gh', 'api', 'repos/DocJlm/llm-from-zero', '--jq',
     '{private: .private, has_pages: .has_pages, default_branch: .default_branch}'],
    cwd=R, capture_output=True, check=True)
repo = json.loads(envrepo.stdout)
assert repo == {'private': True, 'has_pages': False, 'default_branch': 'main'}
git('add', '--', *OWNED)
staged = nul_names(git('diff', '--cached', '--name-only', '-z').stdout)
assert all(owned(p) for p in staged)
assert not any(p.startswith(('.references/', 'docs/', 'labs/')) for p in staged)
whitespace_args = ['-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',
                   'diff', '--cached', '--check']
initial = git(*whitespace_args, check=False)
assert initial.returncode in (0, 2), initial.stderr.decode('utf-8', 'replace')
if initial.returncode:
    offending = set(re.findall(r'^([^\r\n]+?):\d+:', initial.stdout.decode('utf-8', 'replace'), re.M))
    assert offending and offending <= set(evidence_exceptions), sorted(offending)
    evidence_exceptions = sorted(offending)
    final = git(*whitespace_args, '--', '.',
                *[':(exclude)' + p for p in evidence_exceptions], check=False)
    assert final.returncode == 0, (final.stdout + final.stderr).decode('utf-8', 'replace')
else:
    evidence_exceptions = []
report = {
    'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'passed': True, 'baseline': BASE, 'repository': repo,
    'source_and_derived_records_rehashed': 215, 'formal_files_rehashed': 26,
    'all_maintenance_hashes_match': True, 'before_copies_equal_committed_originals': True,
    'journal_mirror_exact': True, 'journal_observations': 61,
    'formal_content': 389, 'navigation': 7, 'docs_labs_unchanged': True,
    'python_syntax_and_json_parse_passed': True,
    'whitespace_full_scope_exit': initial.returncode,
    'whitespace_full_scope_output': initial.stdout.decode('utf-8', 'replace'),
    'exact_evidence_paths_excluded_from_whitespace_only': evidence_exceptions,
    'all_other_staged_whitespace_passed': True,
    'allowed_paths': OWNED, 'staged_paths': sorted(set(staged + [REPORT])),
    'source_snapshots_staged': False, 'public_release': False, 'goal_complete': False,
}
(R / REPORT).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
git('add', '--', REPORT)
assert not git('diff', '--name-only').stdout.strip()
assert not git('ls-files', '--others', '--exclude-standard').stdout.strip()
assert set(nul_names(git('diff', '--cached', '--name-only', '-z').stdout)) == set(report['staged_paths'])
print(json.dumps({
    'passed': True, 'staged_files': len(report['staged_paths']),
    'repository': repo, 'raw_whitespace_exit': initial.returncode,
    'evidence_exceptions': evidence_exceptions,
}, ensure_ascii=False))
