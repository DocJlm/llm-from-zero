"""Independently verify the saved checkpoint and exact mutation scope."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
BASE = 'b6f20e8ffe9c003c5e309fbea583b464ade84740'
allowed = {'HANDOFF.md', 'research/first-edition-remaining-20261021.md',
           'research/implementation-log.md', 'research/model-source-inbox.json'}
def read(p):
    return json.loads((R / p).read_bytes())

manifest = read('research/manifests/seed-2x-primary-v1.json')
records = manifest['primary_sources'] + manifest['derived_files']
for row in records:
    raw = (R / row['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
    assert len(raw) == row['bytes'], row['path']
changed = set(subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=R, text=True).splitlines())
assert changed == allowed, changed
assert not subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip()
before = read('research/seed-2x-primary-v1/before/research/model-source-inbox.json')
after = read('research/model-source-inbox.json')
for obj in (before, after):
    obj['families'] = [x for x in obj['families'] if x['family'] != 'Seed']
assert before == after
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    old = (D / 'before' / rel).read_bytes()
    new = (R / rel).read_bytes()
    # The old first title line and the entire old tail remain byte-identical.
    line_end = old.index(b'\n') + 1
    assert new.startswith(old[:line_end]) and new.endswith(old[line_end:])
rel = 'research/implementation-log.md'
assert (R / rel).read_bytes().startswith((D / 'before' / rel).read_bytes())
assert (R / 'research/reading/seed-2x-primary-v1.jsonl').read_bytes() == (D / 'reading-progress.jsonl').read_bytes()
summary = read('research/seed-2x-primary-v1/reading-summary.json')
assert summary['Seed2_1_text_pages_read'] == summary['Seed2_1_original_pages_viewed'] == []
assert len(summary['Seed2_0_text_pages']) == 78 and len(summary['Seed2_0_original_pages']) == 54
preservation = read('research/seed-2x-primary-v1/preservation-check.json')
assert [preservation[x]['files_checked'] for x in ['Lab159', 'Lab158', 'Lab157']] == [128, 287, 228]
assert preservation['previous_Seed_sources'] == 45 and preservation['previous_Seed_derived'] == 97
for row in manifest['duplicate_version_mapping']:
    assert (R / row['path']).read_bytes() == (R / row['cached_path']).read_bytes()
for path in [D / 'teaching-brief.md', D / 'adoption-next.md', R / 'research/reading/seed-2x-primary-v1.md']:
    assert '\ufffd' not in path.read_text(encoding='utf-8')
result = {'status': 'passed', 'source_and_derived_hashes': len(records),
          'read_journal_records': 95, 'old_tracked_changes_only': sorted(changed),
          'non_Seed_inbox_preserved': True, 'old_maintenance_bytes_preserved': True,
          'formal_markdown_files': len(list((R / 'docs/zh-cn').rglob('*.md'))),
          'Seed2_1_card_read': False, 'public_release': False}
label = sys.argv[1] if len(sys.argv) > 1 else 'verification-v1'
assert label.replace('-', '').isalnum()
out = D / (label + '.json')
assert not out.exists()
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
