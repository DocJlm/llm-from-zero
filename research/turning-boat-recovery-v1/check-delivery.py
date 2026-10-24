from pathlib import Path
import ast, hashlib, json, re, subprocess
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
def read(p): return json.loads(p.read_bytes())
def verify(rows):
    for r in rows:
        assert hashlib.sha256((R/r['path']).read_bytes()).hexdigest() == r['sha256'], r['path']
verify(read(D/'final-draft-source-lock.json'))
verify(read(D/'cache-file-index.json'))
accept = read(R/'research/turning-boat-recovery-acceptance-v1.json')
verify(list(accept['evidence'].values())+[accept['preservation'], accept['maintenance']])
maint = read(D/'maintenance-preservation.json')
for name, change in maint['changes'].items():
    before, after = (D/'before'/name).read_bytes(), (R/name).read_bytes()
    assert hashlib.sha256(before).hexdigest() == change['before_sha256']
    assert hashlib.sha256(after).hexdigest() == change['after_sha256']
    if 'insertion_offset' in change:
        i = change['insertion_offset']
        assert after[:i]+after[i+change['insertion_bytes']:] == before
for name, item in maint['core_Lab152_doc_changes'].items():
    assert hashlib.sha256((R/item['before_path']).read_bytes()).hexdigest() == item['before_sha256']
    assert hashlib.sha256((R/name).read_bytes()).hexdigest() == item['after_sha256']
assert (R/'.gitignore').read_bytes() == (D/'before/.gitignore').read_bytes()+b'labs/152-turning-boat/**/*.pt*\n'
expected = set(maint['changes'])|set(maint['core_Lab152_doc_changes'])|{'.gitignore'}
changed = set(subprocess.check_output(['git', 'diff', 'HEAD', '--name-only'], cwd=R, text=True).splitlines())
assert changed == expected, changed
subprocess.run(['git', '-c', 'core.whitespace=cr-at-eol', 'diff', '--check'], cwd=R, check=True)
assert len(list((R/'docs/zh-cn').rglob('*.md'))) == 348
statuses = {p.name: read(p)['exit_code'] for p in D.glob('*.status.json')}
known = {f'generation-check-{arm}-correct-v1.status.json' for arm in ['text', 'replace', 'concat']}
assert {k for k, v in statuses.items() if v != 0} == known and statuses['finalize-v1.status.json'] == 0
patterns = [re.compile(rb'(?:Sign'+rb'ature|Policy|X-Amz-Credential|X-Amz-Signature)=[A-Za-z0-9%_-]{10,}'),
            re.compile(rb'\b(?:sk|hf)-[A-Za-z0-9]{25,}'),
            re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
files = [p for p in D.rglob('*') if p.is_file()]
files += [R/r['path'] for r in read(D/'lab-file-index.json')]
files += [R/n for n in expected]+[R/'research/reading/turning-boat-recovery-v1.md', R/'research/reading/turning-boat-recovery-files-v1.jsonl',
                                R/'research/manifests/turning-boat-recovery-v1.json', R/'research/turning-boat-recovery-acceptance-v1.json']
text_count, image_count, parsed = 0, 0, 0
for p in set(files):
    if p.name == '.gitignore':
        continue
    assert p.suffix in ['.py', '.md', '.json', '.jsonl', '.log', '.png', '.gif'], p
    if p.suffix in ['.png', '.gif']:
        assert p.is_relative_to(R/'labs/152-turning-boat')
        image_count += 1
        continue
    assert not any(pattern.search(p.read_bytes()) for pattern in patterns), p
    text_count += 1
    if p.suffix == '.py':
        ast.parse(p.read_text(encoding='utf8'))
        parsed += 1
report = {'passed': True, 'source_files_locked': len(read(D/'final-draft-source-lock.json')),
          'lab_files_in_bundle': len(read(D/'lab-file-index.json')), 'formal_content': 341, 'navigation': 7,
          'four_maintenance_three_docs_one_ignore_changes': True, 'old_bytes_preserved_or_before_saved': True,
          'source_and_evidence_digests_verified': True, 'authored_whitespace_passed': True,
          'resolved_initial_checker_failures_retained': sorted(known), 'run_statuses': statuses,
          'text_files_scanned_for_key_or_transient_signature_patterns': text_count, 'original_image_files': image_count,
          'Python_sources_parsed': parsed, 'new_tensor_files_excluded_from_distribution': 508,
          'full_learning_GPU_or_book_completion': False}
with (D/'delivery-check.json').open('x', encoding='utf8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
    f.write('\n')
print({k: report[k] for k in ['passed', 'source_files_locked', 'lab_files_in_bundle', 'text_files_scanned_for_key_or_transient_signature_patterns', 'original_image_files', 'Python_sources_parsed']})
