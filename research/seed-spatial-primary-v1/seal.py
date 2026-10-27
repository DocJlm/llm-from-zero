"""Verify the bounded primary-source batch and seal actual evidence, not unread scope."""
from pathlib import Path
import ast, datetime, hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
BASE = '2b2fede6cbcd333c2988b063dfc9a90115abb5c4'

def read(p):
    return json.loads(p.read_bytes())

def save(p, value):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')

def rec(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

def check(rows):
    for x in rows:
        current = rec(R / x['path'])
        assert current['bytes'] == x['bytes'] and current['sha256'] == x['sha256'], x['path']
    return len(rows)

def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=R)

assert git('rev-parse', 'HEAD').decode().strip() == BASE
assert not git('diff', '--cached', '--name-only').strip(), 'seal before staging'
start = read(D / 'start.json')
assert set(git('diff', 'HEAD', '--name-only').decode().splitlines()) == set(start['before_files'])
assert not git('ls-files', '--', '.references').strip()
for rel in start['before_files']:
    assert git('show', BASE + ':' + rel) == (D / 'before' / rel).read_bytes()

indexes = []
for label, root in [('docs', 'docs/zh-cn'), ('lab154', 'labs/154-star-surface'), ('lab155', 'labs/155-doorway-world')]:
    before = (D / (label + '-index.bin')).read_bytes()
    assert git('ls-files', '-s', '-z', '--', root) == before
    changed = git('diff', 'HEAD', '--name-only', '--', root).decode().splitlines()
    assert changed == ([] if label == 'docs' else [root + '/README.md'])
    indexes.append({'root': root, 'records': len(before.split(b'\0')) - 1,
                    'index_sha256': hashlib.sha256(before).hexdigest(), 'working_tree_changes': changed})
assert [x['records'] for x in indexes] == [412, 2118, 4263]
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 412
assert check(read(R / 'research/table-reader-font-v1/formal-lock.json')['files']) == 41
assert check(read(R / 'research/seed-audio-formal-v1/formal-lock.json')['files']) == 40

for label in ['prepare-v1', 'extra-v1', 'compare-copies-v1', 'numeric-data-v1', 'finite-v1', 'reconcile-v1']:
    assert read(D / (label + '.status.json'))['exit_code'] == 0, label
assert read(D / 'acquire-pages-v1.status.json')['exit_code'] == 1
assert read(D / 'fsdp-doc-v1.status.json')['exit_code'] == 1
assert read(D / 'maintenance-check.json')['passed']
finite = read(D / 'finite-checks-v1.json')
assert finite['passed'] and finite['groups'] == 14 and finite['numeric_cells'] == 498
assert all(x['passed'] for x in finite['checks'])

documents = read(D / 'pdf-index.json')['documents']
assert [(x['name'], x['version'], x['pages']) for x in documents] == [
    ('seed3d1-v1', '2510.19944v1', 24), ('seed3d2-v1', '2605.13862v1', 18), ('depth-anything3-v1', '2511.10647v1', 32)]
primary, derived = [], []
for doc in documents:
    primary += doc['primary_sources']
    derived += doc['extra_derived']
    derived += [p[k] for p in doc['page_records'] for k in ['text', 'image']]
for filename in ['page-acquisition.json', 'extra-acquisition.json']:
    for x in read(D / filename)['files']:
        (derived if x['kind'].startswith('derived_') else primary).append(x)
records = primary + derived
assert len(records) == len({x['path'] for x in records}) == 199
assert {x['path'] for x in records} == {p.relative_to(R).as_posix() for p in (R / '.references' / N).rglob('*') if p.is_file()}
check(records)

ledger = [json.loads(s) for s in (R / f'research/reading/{N}.jsonl').read_text('utf8').splitlines()]
assert len(ledger) == len({x['id'] for x in ledger}) == 49
viewed = {
    'seed3d1-v1': [1, 4, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19],
    'seed3d2-v1': [1, 4, 5, 7, 8, 10, 11, 12, 13, 14],
    'depth-anything3-v1': [1, 3, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 19, 20, 21, 23, 31, 32],
}
coverage, images = [], []
for doc in documents:
    name = doc['name']
    rows = [x for x in ledger if x['source'] == name]
    pages = {p for x in rows for p in x['pages']}
    assert pages == set(range(1, doc['pages'] + 1))
    selected = [p for p in doc['page_records'] if p['page'] in viewed[name]]
    images += [{'source': name, 'page': p['page'], **p['image']} for p in selected]
    coverage.append({'source': name, 'version': doc['version'], 'pages': doc['pages'],
                     'state': 'full_report_text_including_bibliography_and_appendix_read',
                     'original_pages_viewed': viewed[name], 'ledger_ids': [x['id'] for x in rows]})
assert sum(x['pages'] for x in coverage) == 74 and len(images) == 44
for row in ledger:
    if 'lines' not in row:
        continue
    name = row['source']
    p = R / '.references' / N / (name if name.startswith('da3-repository/') else 'pages/' + name + '.txt')
    assert row['lines'] == [1, len(p.read_text('utf8').splitlines())], name
assert sum(x['lines'][1] for x in ledger if x['source'].endswith('-blog')) == 280
failures = read(D / 'page-acquisition.json')['failures']
assert len(failures) == 1 and '404' in failures[0]['error']

for p in D.rglob('*.json'):
    read(p)
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf8'), filename=str(p))

save(D / 'visual-review.json', {
    'scope': 'Actual original-page views performed during this reading batch; acquisition/rendering is not viewing credit.',
    'original_pages_viewed': 44, 'images': images,
    'numbered_figures_on_viewed_pages': 36, 'numbered_tables_on_viewed_pages': 14,
    'all_74_original_pages_viewed': False, 'web_images_viewed': False,
    'dynamic_media_viewed': False, 'audio_listened': False,
    'official_mirror_additional_full_reading_credit': 0})
save(D / 'preservation-check.json', {
    'passed': True, 'parent_commit': BASE, 'indexes': indexes,
    'docs_working_tree_unchanged': True, 'Lab_non_README_index_records_preserved': 6379,
    'Lab_README_exact_state_replacements': 4, 'all_other_tracked_files_unchanged': True,
    'font_formal_files_rehashed': 41, 'audio_formal_files_rehashed': 40,
    'source_snapshots_tracked': False, 'formal_content': 405, 'navigation': 7})
summary = {
    'date': '2026-10-27', 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': BASE, 'previous_goal_turn': 'progress', 'goal_status': 'active',
    'status': 'primary_reading_and_finite_checks_passed_code_adoption_and_formal_authoring_pending',
    'full_reports': 3, 'report_pages': 74, 'coverage': coverage, 'original_pages_viewed': 44,
    'numbered_figures': 36, 'numbered_tables': 14, 'journal_records': 49,
    'blog_texts': 3, 'blog_lines': 280, 'project_text_lines': 93,
    'publication_abstract_metadata_lines': 60, 'product_shell_lines': 38,
    'repository_commit': '3d835ec1a5802d64a8b8b15f817a1ab54809bfe4',
    'repository_actual_read_scope': {'README.md': 328, 'LICENSE': 201},
    'repository_tree_is_discovery_only': True, 'implementation_code_read': False,
    'source_records': 199, 'primary_sources': len(primary), 'derived_files': len(derived),
    'official_mirrors': 3, 'mirror_additional_full_reading_credit': 0,
    'new_Datawhale_credit': 0, 'finite_groups': 14, 'selected_numeric_cells': 498,
    'all_numeric_cells_transcribed': False, 'upstream_model_scores_reproduced': False,
    'Lab_README_repairs': 4, 'existing_Labs_reused': [154, 155],
    'preserved_non_README_Lab_index_records': 6379, 'preserved_docs_index_records': 412,
    'previous_font_formal_files_rehashed': 41, 'previous_audio_formal_files_rehashed': 40,
    'formal_content': 405, 'navigation': 7, 'new_formal_pages': 0,
    'model_calls': 0, 'training_runs': 0, 'GPU_runs': 0, 'weight_downloads': 0,
    'upstream_code_executed': 0, 'dependency_installs': 0, 'paid_cloud_usage': 0,
    'new_agents': 0, 'audio_listened': False, 'video_viewed': False,
    'site_build_run': False, 'preview_started': False, 'source_snapshots_committed': False,
    'preserved_failures': ['one project URL HTTP404', 'PyTorch raw HTML HTTP403; web excerpt retained, no bypass',
                           'Seed3D1 Adobe-GB1 extraction warnings', 'Seed3D2 p4 twelve invalid UTF-8 sequences; raw bytes preserved and page visually reviewed'],
    'source_issues_remain_open': ['DA3 PDF abstract vs arXiv/body percentages', 'DA3 H=KR vs stated pixel-to-world-ray direction; actual code pending',
                                 'DA3 printed ranks, parameter counts, dataset counts and metric cell 0.018', 'Seed3D1 HSDP description vs default documented topology; private grouping unknown'],
    'prior_hydration_warning_open': True, 'whole_book_performance_gate_complete': False,
    'formal_integration': False, 'incremental_training_design_complete': False,
    'family_complete': False, 'public_release': False, 'whole_goal_complete': False,
    'next': f'{N}/adoption-next.md',
    'limits': ['Numeric occurrence checks supplement actual visual row/column inspection; not a full table OCR audit.',
               'Original standard-library examples are finite teaching cases, not neural execution or benchmarks.',
               'Rendered paper figures do not validate videos, mesh assets or real-world physics.',
               'Current README is newer than the 2025 report; no assertion that their settings are identical.']}
save(D / 'final-evidence.json', summary)
save(R / f'research/manifests/{N}.json', {'date': '2026-10-27', 'parent_commit': BASE,
     'primary_sources': primary, 'derived_files': derived, 'reading': summary,
     'journal': f'research/reading/{N}.jsonl', 'source_snapshots_committed': False,
     'note': 'Acquisition-time unread fields remain historical; actual reading scope is in reading and journal. File inventory is not reading credit.'})
save(R / 'research/seed-spatial-primary-acceptance-v1.json', {
     'passed_bounded_primary_reading_acceptance': True, 'summary': summary,
     'reading': f'reading/{N}.md', 'manifest': f'manifests/{N}.json',
     'checks': [f'{N}/finite-checks-v1.json', f'{N}/preservation-check.json', f'{N}/maintenance-check.json', f'{N}/visual-review.json'],
     'formal_integration': False, 'family_complete': False, 'public_release': False, 'whole_goal_complete': False})
excluded = {'check-lock.json', 'seal-v1.log', 'seal-v1.status.json', 'staging-check.json', 'stage-v1.log', 'stage-v1.status.json'}
locked = [p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
locked += [R / rel for rel in start['before_files']]
locked += [R / f'research/reading/{N}.{ext}' for ext in ['md', 'jsonl']]
locked += [R / f'research/manifests/{N}.json', R / 'research/seed-spatial-primary-acceptance-v1.json']
save(D / 'check-lock.json', {'parent_commit': BASE, 'files': [rec(p) for p in locked],
     'note': 'Evidence lock excludes its own file and mutable seal/staging command outputs; upstream snapshots are hash-only in the manifest.'})
print(json.dumps({'passed': True, 'reports': 3, 'pages': 74, 'actual_original_page_views': 44,
                  'source_records': len(records), 'primary': len(primary), 'derived': len(derived),
                  'locked_files': len(locked), 'finite_groups': 14, 'selected_numeric_cells': 498,
                  'whole_goal_complete': False}))
