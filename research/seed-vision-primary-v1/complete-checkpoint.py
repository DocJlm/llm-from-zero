"""Seal a PARTIAL source-reading checkpoint; never claim the full reports are read."""
from pathlib import Path
import ast
import copy
import datetime
import hashlib
import json
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
C = R / '.references' / N
BASE = '31e5de1b5feac896f0eb971a2c3bdad8dc598653'

def read(rel):
    return json.loads((R / rel).read_bytes())

def save(rel, value):
    with (R / rel).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')

def record(p):
    raw = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}

def check(rows):
    for x in rows:
        raw = (R / x['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == x['sha256'], x['path']
        if 'bytes' in x:
            assert len(raw) == x['bytes'], x['path']
        if 'git_blob_sha1' in x:
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == x['git_blob_sha1']
    return len(rows)

assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip() == BASE
changed = subprocess.check_output(['git', 'diff', '--name-only'], cwd=R, text=True).splitlines()
assert changed == ['labs/113-unified-multimodal/README.md'], changed
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 393
assert not subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip()
for label in ['acquire-v1', 'identities-v1', 'papers-v1', 'mechanisms-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code'] == 0

journal = [json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches = []
for p in sorted(D.glob('reading-batch-*.json')):
    batches.extend(json.loads(p.read_bytes()))
assert journal == batches and len(journal) == len({x['id'] for x in journal}) == 57
assert all(x['observation'].strip() for x in journal)
paper_rows = [x for x in journal if x['source'] == 'seedvl-v1.pdf']
text_pages = sorted({x['page'] for x in paper_rows if x['status'] in ['text_read', 'text_and_original_read']})
original_pages = sorted({x['page'] for x in paper_rows if 'original' in x['status']})
assert text_pages == list(range(1, 33)) + list(range(67, 78))
assert original_pages == [1,5,6,9,10,13,14,15,19,22,24,26,27,28,29,30,31,67,68,69]
assert not any(x['source'] == 'bagel-v3.pdf' for x in journal)
mechanisms = read(f'research/{N}/mechanisms-v1.json')
assert mechanisms['status'] == 'passed' and mechanisms['groups'] == 12
assert mechanisms['model_calls'] == mechanisms['upstream_code_runs'] == 0
assert mechanisms['source_input_sha256'] == record(D/'check-inputs.json')['sha256']

acquired = []
for name in ['acquisition', 'identities']:
    acquired += read(f'research/{N}/{name}.json')['files']
check(acquired)
assert len(acquired) == len({x['path'] for x in acquired})
check(read(f'research/{N}/paper-preparation.json')['derived_files'])
primary = [x for x in acquired if not x.get('kind', '').startswith('derived_')]
primary_paths = {x['path'] for x in primary}
derived = [record(p) for p in sorted(C.rglob('*'))
           if p.is_file() and p.relative_to(R).as_posix() not in primary_paths]
assert len(primary) + len(derived) == len({x['path'] for x in primary + derived})
check(primary + derived)
old_source_count = 0
for name in ['seed-prover-primary-v1', 'seed-prover-search-v1']:
    m = read(f'research/manifests/{name}.json')
    old_source_count += check(m['primary_sources'] + m['derived_files'])
assert old_source_count == 349
assert check(read('research/seed-prover-formal-v1/formal-lock.json')['files']) == 14
assert check(read('research/seed-prover-formal-v1/lab-preservation.json')) == 105
repair = read(f'research/{N}/lab113-state-repair.json')
assert record(R/repair['path'])['sha256'] == repair['after_sha256']
assert hashlib.sha256((D/'before'/repair['path']).read_bytes()).hexdigest() == repair['before_sha256']
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf-8'), filename=str(p))

papers = [
    {'name': 'seedvl-v1', 'id': '2505.07062v1', 'pages': 77,
     'text_pages_read': text_pages, 'original_pages_viewed': original_pages,
     'unread_pages': list(range(33, 67)), 'full_report_read': False,
     'original_figure2_scope': 'four example types and designated cell/caption; not every tiny inset label'},
    {'name': 'bagel-v3', 'id': '2505.14683v3', 'pages': 37,
     'text_pages_read': [], 'original_pages_viewed': [],
     'unread_pages': list(range(1, 38)), 'full_report_read': False}]
summary = {
    'date': '2026-10-26', 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': BASE, 'status': 'SeedVL_main_and_evaluation_appendix_read_other_pages_and_BAGEL_pending',
    'papers': papers, 'paper_pages_actually_read': 43, 'original_pages_actually_viewed': 20,
    'pages_rendered_not_automatically_read': 114, 'journal_records': 57,
    'unique_full_research_papers_added': 0, 'new_Datawhale_credit': 0,
    'full_text_read': ['code/seedvl/README.md', 'code/seedvl/LICENSE', 'pages/seedvl-blog.txt'],
    'empty_landing_scope_checked': ['pages/seedvl-old.txt', 'pages/seedvl-tech.txt', 'pages/bagel-project.html'],
    'BAGEL_web_readme_status': 'discovery_only_fixed_raw_document_not_fully_read',
    'BAGEL_model_and_training_files_status': 'identity_acquired_body_unread',
    'mechanism_groups': 12, 'benchmark_rows_reaggregated': 60,
    'historical_either_mode_top_including_ties': 38, 'strict_top_excluding_ties': 37,
    'internal_weighted_totals_recomputed': 5,
    'upstream_code_runs': 0, 'model_calls': 0, 'training_runs': 0, 'GPU_runs': 0,
    'weight_downloads': 0, 'dependency_installs': 0, 'paid_cloud_usage': 0,
    'new_agents': 0, 'new_audio_listening': 0,
    'formal_content': 386, 'navigation': 7, 'new_formal_pages': 0,
    'Lab113_README_status_paragraphs_repaired': 1, 'Lab113_new_execution_credit': 0,
    'prior_formal_files_rehashed': 14, 'prior_lab_files_rehashed': 105, 'prior_source_records_rehashed': 349,
    'primary_records': len(primary), 'derived_records': len(derived),
    'site_rebuild': False, 'new_browser_or_preview': False, 'public_release': False, 'whole_goal_complete': False,
    'next': 'SeedVL33-66 then BAGEL37 pages and selected pinned implementation paths; formal authoring after primary coverage',
    'limits': ['Partial reading is not full-paper credit.',
               '114 prepared pages do not imply114 read pages.',
               'All numeric comparisons are historical source reaggregation or constructed counterexamples, not model reproduction.',
               'Public report prose/table inconsistencies remain documented, not silently corrected.',
               'Fixed source metadata does not imply linked files/media/code were read or executed.']}
save(f'research/{N}/reading-summary.json', summary)
save(f'research/manifests/{N}.json', {'date': '2026-10-26', 'parent_commit': BASE,
    'primary_sources': primary, 'derived_files': derived, 'reading': summary,
    'journal': f'research/reading/{N}.jsonl', 'source_snapshots_committed': False})
destination = R/f'research/reading/{N}.jsonl'
with destination.open('xb') as f:
    f.write((D/'reading-progress.jsonl').read_bytes())
save(f'research/{N}/mechanism-lock.json', {'script': record(D/'mechanism-checks.py'),
    'inputs': record(D/'check-inputs.json'), 'results': [record(D/'mechanisms-v1.json')],
    'source_run_logs': [record(D/'mechanisms-v1.log'), record(D/'mechanisms-v1.status.json')]})
save(f'research/{N}/preservation-check.json', {'baseline': BASE,
    'tracked_changes_before_maintenance': changed, 'existing_docs_unchanged_from_git_baseline': True,
    'lab_changes_only': repair, 'prior_formal_files_rehashed': 14, 'prior_lab_files_rehashed': 105,
    'prior_source_records_rehashed': old_source_count, 'upstream_snapshots_not_tracked': True})
save('research/seed-vision-primary-acceptance-v1.json', {'status': 'partial_primary_reading_and_finite_arithmetic_checked',
    'summary': summary, 'mechanisms': f'{N}/mechanisms-v1.json',
    'reading': f'reading/{N}.md', 'design': f'{N}/experiment-design-addendum.md',
    'next': f'{N}/adoption-next.md', 'formal_integration': False,
    'full_reports_read': False, 'public_release': False, 'whole_goal_complete': False})

paragraphs = [
    '**最新续作定位（Seed视觉来源部分阅读）**：2026-10-26，Goal active，父31e5de1b。Seed1.5-VL v1已读1–32及67–77共43页，实际看20原页；33–66未读。BAGEL v3固定37页与Git/HF身份，正文0页。57观察、0全文论文/0Datawhale新增信用。正式386正文+7导航不变。详reading/seed-vision-primary-v1.md与seed-vision-primary-acceptance-v1.json。',
    f'**实际检查**：12组原创有限复算通过，历史60行按两模式择优含并列得38、严格领先37；五项内部加权总分吻合舍入。{len(primary)+len(derived)}源/派生摘要固定，旧349源/14正式文件/105Lab文件保持。Lab113 README仅修一段旧集成状态，其他字节不动；正文/表格差异已留记录，未冒充模型实测。',
    '**直接下一与边界**：先接SeedVL33–66含定性失败图，再BAGEL全文/固定文档与采用代码；两报告未全文完成，114页渲染不是通读。按seed-vision-primary-v1/adoption-next.md继续，复用1617/Lab113既有范围。0模型/训练/权重/安装/GPU/云费/新代理/试听/预览；其余Seed/家族17方向/Datawhale和全书性能/公开终验保持，继续私有备份，未complete。']
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    before = (D/'before'/rel).read_bytes()
    assert (R/rel).read_bytes() == before
    at = before.index(b'\n') + 1
    block = ('\n' + '\n\n'.join('> '+p for p in paragraphs) + '\n\n').encode('utf-8')
    (R/rel).write_bytes(before[:at] + block + before[at:])
rel = 'research/implementation-log.md'
before = (D/'before'/rel).read_bytes()
assert (R/rel).read_bytes() == before
(R/rel).write_bytes(before + ('\n\n## 2026-10-26：Seed视觉主文与评测口径部分核读\n\n' +
    '\n'.join('- '+p for p in paragraphs) + '\n').encode('utf-8'))
rel = 'research/model-source-inbox.json'
raw = (D/'before'/rel).read_bytes()
assert (R/rel).read_bytes() == raw
text = raw.decode('utf-8')
obj = json.loads(text)
seed = next(x for x in obj['families'] if x['family'] == 'Seed')
previous = copy.deepcopy(seed)
seed['state'] = 'prior_formal_groups_checked_SeedVL_main_evaluation_partial_read_BAGEL_fixed_unread'
seed['next'] = '接seed-vision-primary-v1/adoption-next.md：SeedVL33–66未读，BAGEL37页全文及固定文档/采用源码未读；先补真实阅读再正式专题，其他Seed/全家族17方向/Datawhale与终验继续。'
entry = next(x for x in seed['entries'] if x['name'] == 'Seed1.5-VL与统一多模态BAGEL')
entry['state'] = 'SeedVL_43_of_77_pages_read_BAGEL_0_of_37_pages_read_identities_fixed_no_full_report_credit'
entry['next'] = seed['next']
for url in ['https://arxiv.org/abs/2505.07062v1', 'https://arxiv.org/abs/2505.14683v3',
            'https://github.com/ByteDance-Seed/Seed1.5-VL/tree/f952f84bcd8f720f7e75559b4262578217c48489',
            'https://github.com/ByteDance-Seed/Bagel/tree/a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f',
            'https://huggingface.co/ByteDance-Seed/BAGEL-7B-MoT/tree/5019f57d168e5816e8f3f701b17cc816bb7cf24b']:
    if url not in entry['discovery_sources']:
        entry['discovery_sources'].append(url)
seed['reading_records'] += [f'reading/{N}.md', f'reading/{N}.jsonl']
seed['seed_vision_partial_primary_checkpoint'] = {
    'reading': f'reading/{N}.md', 'manifest': f'manifests/{N}.json',
    'acceptance': 'seed-vision-primary-acceptance-v1.json', 'SeedVL_text_pages': text_pages,
    'SeedVL_original_pages': original_pages, 'BAGEL_text_pages': [], 'observations': 57,
    'new_full_paper_credit': 0, 'new_Datawhale_credit': 0, 'mechanism_groups': 12,
    'formal_integration': False, 'family_complete': False, 'public_release': False}
pos = text.index('"family": "Seed"')
start = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[start:])
assert decoded == previous
oldblock = text[start:start+length]
nl = '\r\n' if '\r\n' in oldblock else '\n'
prefix = text[text.rfind('\n', 0, start)+1:start]
assert not prefix.strip()
lines = json.dumps(seed, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0] + nl + nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start] + replacement + text[start+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes()) == obj
print(json.dumps({'status': 'partial_reading_sealed', 'read_pages': 43, 'viewed_originals': 20,
    'observations': 57, 'mechanism_groups': 12, 'source_records': len(primary)+len(derived),
    'new_full_paper_credit': 0, 'public_release': False}))
