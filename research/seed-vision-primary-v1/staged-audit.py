from pathlib import Path
import hashlib
import json
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
prefixes = ('research/seed-vision-primary-v1/',)
exact = {'HANDOFF.md', 'labs/113-unified-multimodal/README.md',
    'research/first-edition-remaining-20261021.md', 'research/implementation-log.md',
    'research/model-source-inbox.json', 'research/manifests/seed-vision-primary-v1.json',
    'research/reading/seed-vision-primary-v1.jsonl', 'research/reading/seed-vision-primary-v1.md',
    'research/seed-vision-primary-acceptance-v1.json'}
raw = subprocess.check_output(['git', 'diff', '--cached', '--name-only', '-z'], cwd=R)
paths = [x.decode('utf-8') for x in raw.split(b'\0') if x]
assert len(paths) == 61
assert all(p in exact or p.startswith(prefixes) for p in paths)
assert not subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip()
args = ['git', '-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',
        'diff', '--cached', '--check']
check = subprocess.run(args, cwd=R, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
assert check.returncode == 0 and not check.stdout
assert (D/'whitespace-v1.log').read_bytes() == b''
result = {'status': 'passed', 'staged_files_before_this_audit_and_log': len(paths),
    'allowlisted_scope_only': True, 'upstream_snapshots_tracked': False,
    'whitespace_command': args, 'whitespace_exit_code': check.returncode,
    'whitespace_output_bytes': 0,
    'line_ending_note': 'Default git check treated preserved CRLF as trailing whitespace. Explicit cr-at-eol passes without rewriting source evidence or backups.',
    'staged_path_list_sha256': hashlib.sha256(raw).hexdigest(),
    'new_source_reading_credit': 0, 'public_release': False}
with (D/'staged-audit-v1.json').open('x', encoding='utf-8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(result))
