"""Check evidence identities, partial-reading counts and byte-preserving maintenance."""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name

def read(p):
    return json.loads(p.read_bytes())

def check_record(row):
    raw = (R / row['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
    assert len(raw) == row['bytes']

for row in [read(D/'mechanism-lock.json')['script'], read(D/'mechanism-lock.json')['inputs']]:
    check_record(row)
for row in read(D/'mechanism-lock.json')['results'] + read(D/'mechanism-lock.json')['source_run_logs']:
    check_record(row)
summary = read(D/'reading-summary.json')
assert summary['unique_full_research_papers_added'] == 0
assert not any(x['full_report_read'] for x in summary['papers'])
assert summary['paper_pages_actually_read'] == 43 and summary['original_pages_actually_viewed'] == 20
assert (R/f'research/reading/{N}.jsonl').read_bytes() == (D/'reading-progress.jsonl').read_bytes()
assert read(R/f'research/manifests/{N}.json')['reading'] == summary
assert read(R/'research/seed-vision-primary-acceptance-v1.json')['summary'] == summary

maintenance = ['HANDOFF.md', 'research/first-edition-remaining-20261021.md',
               'research/implementation-log.md', 'research/model-source-inbox.json']
for rel in maintenance[:2]:
    before = (D/'before'/rel).read_bytes()
    after = (R/rel).read_bytes()
    at = before.index(b'\n') + 1
    assert after.startswith(before[:at]) and after.endswith(before[at:])
    addition = after[at:len(after)-len(before[at:])]
    assert addition.count('> **'.encode('utf-8')) == 3
assert (R/maintenance[2]).read_bytes().startswith((D/'before'/maintenance[2]).read_bytes())

before_text = (D/'before'/maintenance[3]).read_bytes().decode('utf-8')
after_text = (R/maintenance[3]).read_bytes().decode('utf-8')
def bounds(text):
    pos = text.index('"family": "Seed"')
    start = text.rfind('{', 0, pos)
    obj, length = json.JSONDecoder().raw_decode(text[start:])
    return start, start + length, obj
a, b, old_seed = bounds(before_text)
c, e, new_seed = bounds(after_text)
assert before_text[:a] == after_text[:c] and before_text[b:] == after_text[e:]
mutable = {'state', 'next', 'reading_records', 'entries', 'seed_vision_partial_primary_checkpoint'}
for key in old_seed:
    if key not in mutable:
        assert old_seed[key] == new_seed[key], key
assert new_seed['reading_records'][:-2] == old_seed['reading_records']
old_entries = {x['name']: x for x in old_seed['entries']}
new_entries = {x['name']: x for x in new_seed['entries']}
assert old_entries.keys() == new_entries.keys()
for name in old_entries:
    if name != 'Seed1.5-VL与统一多模态BAGEL':
        assert old_entries[name] == new_entries[name], name

repair = read(D/'lab113-state-repair.json')
old_lines = (D/'before'/repair['path']).read_bytes().splitlines(keepends=True)
new_lines = (R/repair['path']).read_bytes().splitlines(keepends=True)
assert len(old_lines) == len(new_lines)
assert sum(a != b for a, b in zip(old_lines, new_lines)) == 1
assert hashlib.sha256((R/repair['path']).read_bytes()).hexdigest() == repair['after_sha256']
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'docs'], cwd=R).strip()
changed = subprocess.check_output(['git', 'diff', '--name-only'], cwd=R, text=True).splitlines()
assert set(changed) == set(maintenance + [repair['path']])

# Validate current JSON/Python artifacts; preserved before/ files retain earlier bytes.
json_count = py_count = 0
for p in sorted(D.rglob('*')):
    if not p.is_file() or 'before' in p.relative_to(D).parts:
        continue
    if p.suffix == '.json':
        read(p)
        json_count += 1
    elif p.suffix == '.jsonl':
        for line in p.read_text('utf-8').splitlines():
            if line.strip():
                json.loads(line)
        json_count += 1
    elif p.suffix == '.py':
        ast.parse(p.read_text('utf-8'), filename=str(p))
        py_count += 1
links = 0
for p in [R/f'research/reading/{N}.md', D/'adoption-next.md', D/'experiment-design-addendum.md']:
    for target in re.findall(r'\]\(([^)]+)\)', p.read_text('utf-8')):
        if '://' not in target and not target.startswith('#'):
            assert (p.parent/target.split('#')[0]).exists(), (p, target)
            links += 1
result = {'status': 'passed', 'JSON_and_JSONL_files_parsed': json_count,
    'Python_files_parsed': py_count, 'relative_document_links': links,
    'original_maintenance_bytes_preserved': True, 'other_families_bytes_preserved': True,
    'other_Seed_entries_unchanged': True, 'Lab113_changed_lines': 1,
    'docs_unchanged': True, 'full_paper_credit': 0, 'new_model_or_training_execution': 0,
    'site_rebuild_required_for_this_research_batch': False, 'whole_goal_complete': False}
with (D/'verification-v1.json').open('x', encoding='utf-8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(result))
