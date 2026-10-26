"""Seal actual reading and update only the existing four maintenance paths."""
from pathlib import Path
import copy
import datetime
import hashlib
import json
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
NAME = D.name
BASE = 'c889cafb14f823aa0a993264bdb9ef3122e5a2ea'

def read(rel):
    return json.loads((R / rel).read_bytes())

def save(rel, value):
    with (R / rel).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')

def check_records(rows):
    for row in rows:
        raw = (R / row['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
        if 'bytes' in row:
            assert len(raw) == row['bytes'], row['path']
    return len(rows)

assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip() == BASE
assert not subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=R).strip()
assert not subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip()
journal = [json.loads(s) for s in (D / 'reading-progress.jsonl').read_text(encoding='utf-8').splitlines()]
card = [x for x in journal if x['source'] == 'seed2.1-card']
initial = [x for x in card if x['status'] in ('text_read', 'text_and_original_page_read')]
pages = sorted(x['page'] for x in initial)
original = sorted({x['page'] for x in card if x['status'] in ('text_and_original_page_read', 'original_page_read_after_text')})
assert pages == list(range(1, 74)) and len(card) == 75 and len(journal) == 78
assert len(original) == 52
assert all(x['observation'].strip() for x in journal)
assert len({x['source'] for x in journal if x['source'] != 'seed2.1-card'}) == 3
start = read(f'research/{NAME}/start.json')
reused = copy.deepcopy(start['source_records'])
new = read(f'research/{NAME}/metric-acquisition.json')['files'] + read(f'research/{NAME}/detail-acquisition.json')['files']
records = reused + new
assert len(records) == 163 and len({x['path'] for x in records}) == 163
check_records(records)
new_disk = {p.relative_to(R).as_posix() for p in (R / '.references' / NAME).rglob('*') if p.is_file()}
assert new_disk == {x['path'] for x in new}
for row in records:
    if row['path'].endswith('seed2.1-fresh.pdf'):
        row['reading_status_current'] = '73_prose_appendix_pages_read_52_original_pages_viewed_embedded_assets_not_fully_audited'
    elif row.get('kind') == 'primary_HTML':
        row['reading_status_current'] = 'metric_sections_only_no_full_paper_credit'
primary = [x for x in records if x.get('kind') in ('fresh_official_PDF', 'official_HTML', 'primary_HTML')]
derived = [x for x in records if x not in primary]
assert len(primary) == 6 and len(derived) == 157
preservation = {}
for label, lock in [('Lab159', 'research/belief-query-data-v1/lab-source-lock.json'),
                    ('Lab158', 'research/two-counter-run-v1/lab-source-lock.json'),
                    ('Lab157', 'research/warehouse-route-queue-v1/lab-source-lock.json')]:
    preservation[label] = {'lock': lock, 'files_checked': check_records(read(lock)['files'])}
old = read('research/manifests/seed-modern-primary-v1.json')
preservation['seed_modern_sources'] = check_records(old['sources'])
preservation['seed_modern_derived'] = check_records(old['page_text_raw_and_renders'])
old = read('research/manifests/seed-2x-primary-v1.json')
preservation['seed_2x_previous_source_and_derived_records'] = check_records(old['primary_sources'] + old['derived_files'])
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 382
arithmetic = read(f'research/{NAME}/arithmetic-v1.json')
assert arithmetic['status'] == 'passed' and arithmetic['exhaustive_binary_matrices'] == 512
assert len(arithmetic['authored_counterexamples']) == 6
assert arithmetic['model_calls'] == arithmetic['upstream_benchmark_runs'] == arithmetic['training_runs'] == 0
summary = {'date': '2026-10-26', 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': BASE, 'stage_state': 'Seed2_1_prose_appendix_read_metric_definitions_checked',
    'journal_records': len(journal), 'model_card_journal_records': len(card),
    'text_pages': pages, 'original_pages': original, 'detail_crops_viewed': ['page-61-result-crop.png'],
    'figures_viewed': list(range(1,39)), 'tables_viewed': list(range(1,12)),
    'new_model_card_prose_units': 1, 'selected_metric_papers': 3,
    'new_full_research_paper_credit': 0, 'new_Datawhale_credit': 0,
    'new_launch_article_credit': 0, 'full_embedded_source_code_audits': 0,
    'model_calls': 0, 'training_runs': 0, 'upstream_benchmark_runs': 0, 'upstream_case_executions': 0,
    'GPU_runs': 0, 'paid_cloud_usage': 0, 'dependency_installs': 0, 'new_agents': 0,
    'new_audio_listening': 0, 'new_video_playbacks': 0,
    'formal_content': 375, 'navigation': 7, 'new_formal_pages': 0,
    'public_release': False, 'whole_goal_complete': False,
    'limits': ['Tiny embedded attachments and code projects not fully audited',
        'Specialist case conclusions not independently certified', 'Internal showcase links and videos not opened',
        'Metric paper repositories and grader code not audited',
        'Seed self-test revision/subset parity with benchmark papers not established']}
save(f'research/{NAME}/reading-summary.json', summary)
target = R / f'research/reading/{NAME}.jsonl'
assert not target.exists()
target.write_bytes((D / 'reading-progress.jsonl').read_bytes())
save(f'research/manifests/{NAME}.json', {'date':'2026-10-26','parent_commit':BASE,
    'primary_sources':primary,'derived_files':derived,'primary_file_count':len(primary),
    'derived_file_count':len(derived),'reused_records':155,'new_cached_records':8,
    'reading':summary,'reading_journal':f'research/reading/{NAME}.jsonl',
    'previous_manifest':'research/manifests/seed-2x-primary-v1.json','source_snapshots_committed':False})
save(f'research/{NAME}/preservation-check.json', preservation)
save('research/seed-21-primary-acceptance-v1.json', {'status':'reading_and_teaching_counterexamples_checked_formal_integration_pending',
    'parent_commit':BASE,'reading':summary,'source_and_derived_hashes_checked':len(records),
    'preservation':preservation,'arithmetic':f'{NAME}/arithmetic-v1.json',
    'authored_counterexamples':6,'exhaustive_binary_matrices':512,
    'formal_integration':False,'site_rebuild_required_for_research_only_change':False,
    'whole_goal_complete':False,'public_release':False,'next':f'{NAME}/adoption-next.md'})
paragraphs = [
    '**最新续作定位（Seed2.1阅读与指标核查）**：2026-10-26，Goal active，父c889cafb。2.1模型卡73页正文/附录、52页原图（38图11表）及1局部裁切已读；Workspace/ProgramBench/ClawEval仅指标选读。78条观察见reading/seed-21-primary-v1.md与seed-21-primary-acceptance-v1.json；正式375正文+7导航不变。',
    '**实际检查**：155复用+8新缓存共163摘要核验；6原创反例/512三题三次二元安排与源算术通过。ProgramBench前两项是百分比，Workspace的@是评分项门槛，ClawEval三次皆过与至少一次分开。源图表/GUI比例/验证精度/Err:502差异保留；旧三Lab643文件、45源97派生与上批320摘要保持。',
    '**直接下一与边界**：按seed-21-primary-v1/adoption-next.md写2.x模型/原始资料两篇完整候选与复用实验伴随材料，再正式页、其余Seed分支/全家族17方向/Datawhale逐篇和最终公开验收。不再从2.1第一页重读；微型附件/全代码/专业结论/视频未全核，0新论文全文/Datawhale/模型/训练/安装/GPU/代理/听核/云费。私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old = (D / 'before' / rel).read_bytes()
    assert (R / rel).read_bytes() == old
    at = old.index(b'\n') + 1
    block = ('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')
    (R / rel).write_bytes(old[:at]+block+old[at:])
rel = 'research/implementation-log.md'
old = (D/'before'/rel).read_bytes()
assert (R/rel).read_bytes() == old
block = '\n\n## 2026-10-26：Seed2.1正文附录与交付计分边界\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n'
(R/rel).write_bytes(old+block.encode('utf-8'))
rel = 'research/model-source-inbox.json'
raw = (D/'before'/rel).read_bytes()
assert (R/rel).read_bytes() == raw
text = raw.decode('utf-8')
obj = json.loads(text)
seed = next(x for x in obj['families'] if x['family']=='Seed')
previous = copy.deepcopy(seed)
seed['state'] = 'Seed2_0_and_2_1_card_prose_read_metric_sections_checked_formal_2x_pending_other_branches_pending'
seed['next'] = '按seed-21-primary-v1/adoption-next.md写2.x模型/原始资料完整候选及复用实验伴随材料，后正式页；其余全家族17方向/Datawhale逐篇和最终公开验收保持。'
seed['entries'][0]['next'] = '早期Thinking、Seed-OSS及1.6/1.8正式组已核；2.0/2.1正文附录已读，直接2.x候选与正式化，再其余分支和全书。'
seed['entries'][2]['state'] = 'Seed1_6_1_8_formal_checked_Seed2_0_2_1_prose_read_2x_formal_pending'
seed['entries'][2]['next'] = '2.0的78页/54原图及2.1的73页/52原图已读，ProgramBench等三项指标选读；写两专题候选及必要原创伴随材料，不强制新神经训练。'
seed['reading_records'] += [f'reading/{NAME}.md',f'reading/{NAME}.jsonl']
seed['seed_21_reading_checkpoint'] = {'reading':f'reading/{NAME}.md','manifest':f'manifests/{NAME}.json',
    'acceptance':'seed-21-primary-acceptance-v1.json','text_pages':73,'original_pages':52,
    'journal_records':78,'metric_papers_selected':3,'new_full_paper_credit':0,'new_Datawhale_credit':0,
    'source_records':163,'authored_counterexamples':6,'binary_arrangements_checked':512,
    'model_calls':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos = text.index('"family": "Seed"')
start_at = text.rfind('{',0,pos)
decoded,length = json.JSONDecoder().raw_decode(text[start_at:])
assert decoded == previous
old_block = text[start_at:start_at+length]
nl = '\r\n' if '\r\n' in old_block else '\n'
prefix = text[text.rfind('\n',0,start_at)+1:start_at]
assert not prefix.strip()
lines = json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement = lines[0] + nl + nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start_at]+replacement+text[start_at+length:]).encode('utf-8'))
assert json.loads((R/rel).read_bytes())['families'] == obj['families']
print(json.dumps({'status':'sealed','journal':len(journal),'text_pages':len(pages),
    'original_pages':len(original),'source_records':len(records),'formal_content':375,
    'public_release':False},ensure_ascii=False))
