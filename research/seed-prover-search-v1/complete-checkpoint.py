"""Seal the bounded reading checkpoint; preserve earlier bytes and scope."""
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
BASE = '61681316a5289c03c26a52c8120022904d486e6d'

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
assert not subprocess.check_output(['git', 'diff', '--name-only'], cwd=R).strip()
journal = [json.loads(x) for x in (D / 'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches = []
for p in sorted(D.glob('reading-batch-*.json')):
    batches.extend(json.loads(p.read_bytes()))
assert journal == batches and len(journal) == len({x['id'] for x in journal}) == 104
assert all(x['observation'].strip() for x in journal)
for name, pages in [('bfs-v3', 12), ('delta-v1', 28), ('bfs2-v2', 34)]:
    assert {x.get('page') for x in journal if x['source'] == name + '.pdf'} == set(range(1, pages + 1))
mechanisms = read(f'research/{N}/mechanisms-v2.json')
assert mechanisms['status'] == 'passed' and mechanisms['groups'] == 11
assert read(f'research/{N}/mechanisms-v1.status.json')['exit_code'] == 1
assert not (D / 'mechanisms-v1.json').exists()
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 390
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf-8'), filename=str(p))

acquired = []
for name in ['acquisition', 'code-acquisition', 'selected-code-acquisition']:
    acquired.extend(read(f'research/{N}/{name}.json')['files'])
check(acquired)
assert len(acquired) == len({x['path'] for x in acquired})
check(read(f'research/{N}/paper-preparation.json')['derived_files'])
primary = [x for x in acquired if not x.get('kind', '').startswith('derived_')]
primary_paths = {x['path'] for x in primary}
derived = [record(p) for p in sorted(C.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in primary_paths]
records = primary + derived
assert len(records) == len({x['path'] for x in records})
check(records)
previous = read('research/manifests/seed-prover-primary-v1.json')
old_count = check(previous['primary_sources'] + previous['derived_files'])
assert old_count == 143

papers = [
    {'id': '2502.03438v3', 'name': 'bfs-v3', 'pages': 12, 'text_pages': list(range(1, 13)),
     'original_pages': [3, 4, 6, 7, 8, 9, 11, 12], 'figures': 9, 'tables': 1},
    {'id': '2507.15225v1', 'name': 'delta-v1', 'pages': 28, 'text_pages': list(range(1, 26)),
     'image_only_code_pages_fully_read': [26, 27, 28],
     'original_pages': [2, 4, 6, 8, 9, 10, 12, 13, 14, 20, 21, 22, 23, 24, 25, 26, 27, 28],
     'figures': 8, 'figure_numbers': [1, 2, 3, 4, 5, 7, 8, 9], 'tables': 1, 'algorithms': 3},
    {'id': '2509.06493v2', 'name': 'bfs2-v2', 'pages': 34, 'text_pages': list(range(1, 35)),
     'original_pages': [4, 5, 6, 7, 9, 13, 14, 17, 20, 21, 23, 24, 25, 26, 28, 29, 30, 31, 32, 34],
     'figures': 4, 'tables': 1}]
for paper in papers:
    rows = [x for x in journal if x['source'] == paper['name'] + '.pdf']
    assert {x['page'] for x in rows if 'original' in x['status']} == set(paper['original_pages'])
selected = read(f'research/{N}/selected-code-acquisition.json')['files']
assert len(selected) == 23
duplicate_init = [f'.references/{N}/code/bfs2/src/{s}/__init__.py' for s in ['plan', 'search']]
full_read_files = [x['path'] for x in selected if x['path'] not in duplicate_init]
identity = mechanisms['results']['source_identity_and_deduplication']
summary = {
    'date': '2026-10-26', 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': BASE, 'stage_state': 'three_historical_reports_and_adopted_search_code_read_teaching_companion_pending',
    'papers': papers, 'unique_full_research_papers_added': 3, 'paper_pages': 74,
    'all_pages_rendered': 74, 'original_pages_viewed': 46, 'numbered_figures': 21, 'tables': 3,
    'algorithms': 3, 'journal_records': 104, 'new_Datawhale_credit': 0,
    'BFS2_commit': identity['BFS2_commit'], 'Delta_alias_commit': identity['Delta_alias_commit'],
    'HF_model_id': identity['hf_model_id'], 'HF_revision': identity['hf_revision'],
    'BFS2_selected_files': 23, 'BFS2_selected_files_full_read': full_read_files,
    'BFS2_selected_duplicate_initializers': duplicate_init, 'BFS2_README_full_read': True,
    'BFS2_license_scope': 'tail_read_and_common_Apache_terms_whitespace_normalized_duplicate',
    'BFS2_full_benchmark_data_read': False, 'BFS2_assets_or_video_viewed': False,
    'HF_full_text_files_read': ['README.md', 'config.json', 'generation_config.json'],
    'duplicates': identity['duplicates'], 'Delta_agent_implementation_read': False,
    'isolated_upstream_functions_executed': ['parse_have'], 'isolated_parser_cases': 7,
    'upstream_pipeline_runs': 0, 'Lean_compilations': 0, 'model_calls': 0, 'training_runs': 0,
    'weight_downloads': 0, 'dependency_installs': 0, 'GPU_runs': 0, 'paid_cloud_usage': 0,
    'new_agents': 0, 'new_audio_listening': 0, 'formal_content': 383, 'navigation': 7,
    'new_formal_pages': 0, 'mechanism_groups': 11, 'initial_own_fixture_failure_preserved': True,
    'primary_records': len(primary), 'derived_records': len(derived),
    'public_release': False, 'whole_goal_complete': False,
    'limits': ['Reading a report does not verify all empirical claims.',
               'Only selected public inference/planning code was read; not the full benchmark, dependencies, or training pipeline.',
               'Delta pseudocode counts are literal analysis, not measurements of its internal agent.',
               'One isolated pure parser ran; no upstream module import, Lean, neural inference, or training.',
               'Finite and analytic examples are not Seed-Prover performance results.',
               'Prior core reports, duplicate README/license, and blog rereading receive no new credit.']}
save(f'research/{N}/reading-summary.json', summary)
save(f'research/manifests/{N}.json', {'date': '2026-10-26', 'parent_commit': BASE,
    'primary_sources': primary, 'derived_files': derived, 'reading': summary,
    'journal': f'research/reading/{N}.jsonl', 'source_snapshots_committed': False})
destination = R / f'research/reading/{N}.jsonl'
assert not destination.exists()
destination.write_bytes((D / 'reading-progress.jsonl').read_bytes())
save(f'research/{N}/mechanism-lock.json', {'script': record(D / 'mechanism-checks.py'),
    'results': [record(D / 'mechanisms-v2.json')], 'neural_runs': 0, 'Lean_compilations': 0,
    'isolated_upstream_functions_executed': 1})
save(f'research/{N}/preservation-check.json', {'baseline': BASE,
    'tracked_files_changed_before_maintenance': [], 'existing_docs_and_labs_unchanged_from_git_baseline': True,
    'prior_Seed_core_source_records_rehashed': old_count,
    'upstream_source_snapshots_not_tracked': not bool(subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip())})
save('research/seed-prover-search-acceptance-v1.json', {
    'status': 'local_historical_reading_source_and_analytic_checkpoint_checked', 'parent_commit': BASE,
    'reading': summary, 'source_and_derived_hashes': len(records), 'mechanisms': f'{N}/mechanisms-v2.json',
    'design_addendum': f'{N}/experiment-design-addendum.md', 'next': f'{N}/adoption-next.md',
    'formal_integration': False, 'site_rebuild': False, 'public_release': False, 'whole_goal_complete': False})

paragraphs = [
    '**最新续作定位（Seed逐步证明历史与源码）**：2026-10-26，Goal active，父61681316。BFS v3/Delta v1/BFS-V2 v2全74页已读，46原页/21图3表3算法，104观察、3篇去重全文；两核心报告沿用上批。正式383正文+7导航保持。详reading/seed-prover-search-v1.md与seed-prover-search-acceptance-v1.json。',
    f'**实际检查**：{len(records)}源/派生摘要，BFS-V2选定21文件全文+2同字节init去重、README与许可范围核对；11组原创检查通过，唯一上游执行为隔离parse_have七例，0Lean/模型/完整管线。demo7题60条计划的split/缺have/占位版本已记。旧核心143源摘要与docs/labs保持；原创三角式录错的v1失败及v2修正保留。',
    '**直接下一与边界**：按seed-prover-search-v1/adoption-next.md做形式数学模型专题、两核心带读候选与Lab63/64独立伴随包；根预算/完整重放/缓存身份设计已补。三历史报告不再待读；其他证明/完整题库/依赖未全读，0训练/GPU/安装/云费/新代理/试听/预览。继续其余Seed/全家族17方向/Datawhale与终验公开，私有备份，未complete。']
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    before = (D / 'before' / rel).read_bytes()
    assert (R / rel).read_bytes() == before
    at = before.index(b'\n') + 1
    block = ('\n' + '\n\n'.join('> ' + x for x in paragraphs) + '\n\n').encode('utf-8')
    (R / rel).write_bytes(before[:at] + block + before[at:])
rel = 'research/implementation-log.md'
before = (D / 'before' / rel).read_bytes()
assert (R / rel).read_bytes() == before
(R / rel).write_bytes(before + ('\n\n## 2026-10-26：Seed历史逐步证明、修复预算与最终核验\n\n' +
    '\n'.join('- ' + x for x in paragraphs) + '\n').encode('utf-8'))
rel = 'research/model-source-inbox.json'
raw = (D / 'before' / rel).read_bytes()
assert (R / rel).read_bytes() == raw
text = raw.decode('utf-8')
obj = json.loads(text)
seed = next(x for x in obj['families'] if x['family'] == 'Seed')
prior_seed = copy.deepcopy(seed)
seed['state'] = 'prior_formal_groups_checked_Prover_two_core_three_historical_reports_and_search_sources_read_teaching_pending'
seed['next'] = '按seed-prover-search-v1/adoption-next.md做形式数学专题/两核心带读候选与Lab63/64伴随包；BFS/Delta/V2全文与采用代码已读，不重复计信用；其余Seed、全家族17方向、Datawhale与终验继续。'
entry = next(x for x in seed['entries'] if x['name'] == 'Seed-Prover与形式化数学')
entry['state'] = 'two_core_three_historical_reports_full_read_adopted_inference_sources_read_one_isolated_parser_run_no_Lean'
entry['next'] = seed['next']
for url in ['https://arxiv.org/abs/2502.03438v3', 'https://arxiv.org/abs/2507.15225v1',
            'https://arxiv.org/abs/2509.06493v2',
            'https://github.com/ByteDance-Seed/BFS-Prover-V2/tree/ada0f976e95b09e0b9efa8f171fdf4b09e161ba0',
            'https://huggingface.co/ByteDance-Seed/BFS-Prover-V1-7B/tree/750e39030cf25f4af4fcdc81d358123659656cbe']:
    if url not in entry['discovery_sources']:
        entry['discovery_sources'].append(url)
seed['reading_records'] += [f'reading/{N}.md', f'reading/{N}.jsonl']
seed['seed_prover_search_reading_checkpoint'] = {
    'reading': f'reading/{N}.md', 'manifest': f'manifests/{N}.json',
    'acceptance': 'seed-prover-search-acceptance-v1.json', 'report_pages': 74,
    'original_pages': 46, 'journal_records': 104, 'new_full_paper_credit': 3,
    'new_Datawhale_credit': 0, 'mechanism_groups': 11, 'Lean_compilations': 0,
    'isolated_upstream_functions_executed': 1, 'model_calls': 0,
    'formal_integration': False, 'family_complete': False, 'public_release': False}
pos = text.index('"family": "Seed"')
start = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[start:])
assert decoded == prior_seed
oldblock = text[start:start + length]
nl = '\r\n' if '\r\n' in oldblock else '\n'
prefix = text[text.rfind('\n', 0, start) + 1:start]
assert not prefix.strip()
lines = json.dumps(seed, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0] + nl + nl.join(prefix + x for x in lines[1:])
(R / rel).write_bytes((text[:start] + replacement + text[start + length:]).encode('utf-8'))
assert json.loads((R / rel).read_bytes()) == obj
print(json.dumps({'status': 'sealed', 'records': len(records), 'primary': len(primary),
    'derived': len(derived), 'journal': 104, 'new_full_papers': 3,
    'formal_content': 383, 'public_release': False}))
