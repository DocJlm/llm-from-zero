from pathlib import Path
import hashlib, json, subprocess
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
def read(path): return json.loads(path.read_bytes())
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4194304), b''):
            h.update(block)
    return h.hexdigest()
def verify(rows, redirects=None):
    for row in rows:
        name = (redirects or {}).get(row['path'], row['path'])
        assert sha(R/name) == row['sha256'], row['path']
old = read(R/'research/turning-boat-core-v1/preservation-check.json')
cache = 0
for group in old['old_cache']:
    rows = read(R/'research'/group['batch']/'cache-file-index.json')
    verify(rows)
    cache += len(rows)
assert cache == 3124
historical = read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json')
verify(historical)
core151 = {k: v['before_path'] for k, v in read(R/'research/preserve-edits-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'].items()}
core149 = read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha']
readme151 = old['historical_Lab151_readme_redirect']
docs152 = {f'labs/152-turning-boat/{n}': f'research/turning-boat-recovery-v1/before/labs/152-turning-boat/{n}' for n in ['README.md', 'SOURCES.md', 'training-design.md']}
locks = dict(old['thirty_candidate_locks'])
locks['turning-boat-core-v1'] = 30
for batch, n in locks.items():
    name = 'final-draft-source-lock-v2.json' if batch in ['hunyuan-image-primary-v1', 'hunyuan-image-code-v1', 'preserve-edits-recovery-v1', 'hunyuan-video-primary-v1'] else 'final-draft-source-lock.json'
    rows = read(R/'research'/batch/name)
    redirect = {}
    if batch == 'index-reuse-core-v1': redirect = {k: 'research/index-reuse-recovery-v1/before/lab-core/'+Path(k).name for k in core149}
    if batch == 'preserve-edits-core-v1': redirect = core151
    if batch == 'preserve-edits-recovery-v1': redirect = readme151
    if batch == 'turning-boat-core-v1': redirect = docs152
    verify(rows, redirect)
    assert len(rows) == n
for batch, n in old['lab_files'].items():
    rows = read(R/'research'/batch/'lab-file-index.json')
    verify(rows, core151 if batch == 'preserve-edits-core-v1' else None)
    assert len(rows) == n
rows151 = read(R/'research/preserve-edits-recovery-v1/lab-file-index.json')
verify(rows151, readme151)
assert len(rows151) == 5223
rows152 = read(R/'research/turning-boat-core-v1/lab-file-index.json')
verify(rows152, docs152)
assert len(rows152) == 16484
formal = {}
for batch in ['hunyuan-hy4-formal-v1', 'hunyuan-ocr-formal-v1', 'hunyuan-image-formal-v1']:
    for row in read(R/'research'/batch/'final-source-lock.json'):
        formal[row['path']] = row
verify(list(formal.values()))
assert len(formal) == 324
tensors = []
for batch in ['state-budget-recovery-v1', 'rule-drafts-recovery-v1', 'index-reuse-recovery-v1', 'faithful-cells-recovery-v1', 'preserve-edits-recovery-v1']:
    tensors += read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors)
assert len(tensors) == 303
assert (R/'.gitignore').read_bytes() == (D/'before/.gitignore').read_bytes()+b'labs/152-turning-boat/**/*.pt*\n'
changed = subprocess.check_output(['git', 'diff', 'HEAD', '--name-only', '--', 'docs', 'labs', 'package.json', 'package-lock.json', '.gitignore'], cwd=R, text=True).splitlines()
assert set(changed) <= set(docs152)|{'.gitignore'}, changed
report = {'passed': True, 'old_cache_files': cache, 'old_cache': old['old_cache'], 'historical_sources': len(historical),
          'thirty_one_candidate_locks': locks, 'lab_files': old['lab_files'], 'Lab151_files': 5223,
          'historical_Lab151_readme_redirect': readme151, 'core_Lab152_files': 16484,
          'core_Lab152_document_before_redirects': docs152, 'current_formal_unique_files': len(formal),
          'local_old_tensors_unchanged': len(tensors), 'formal_content': 341, 'navigation': 7,
          'ignore_change_exactly_one_Lab152_tensor_rule': True, 'all_older_sources_and_experiments_preserved': True}
with (D/'preservation-check.json').open('x', encoding='utf8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
    f.write('\n')
print({k: v for k, v in report.items() if k not in ['old_cache', 'thirty_one_candidate_locks', 'lab_files']})
