"""Seal the completed Seed2.0 reading unit; Seed2.1 remains unread."""
from pathlib import Path
import copy
import datetime
import hashlib
import json
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
NAME = D.name
BASE = 'b6f20e8ffe9c003c5e309fbea583b464ade84740'

def read(path):
    return json.loads((R / path).read_bytes())

def save(path, value):
    p = R / path
    assert not p.exists(), p
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check_records(rows):
    for row in rows:
        p = R / row['path']
        assert p.is_file(), p
        assert sha(p) == row['sha256'], p
        if 'bytes' in row:
            assert p.stat().st_size == row['bytes'], p
    return len(rows)

assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip() == BASE
assert not subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=R).strip()
assert not subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip()
journal = [json.loads(x) for x in (D / 'reading-progress.jsonl').read_text(encoding='utf-8').splitlines()]
card = [x for x in journal if x['source'] == 'seed2.0-card']
text_pages = sorted({x['page'] for x in card if x['status'] != 'arithmetic_followup'})
original_pages = sorted({x['page'] for x in card if x['status'] in {'text_and_original_page_read', 'original_page_read_after_text'}})
assert text_pages == list(range(1, 79))
assert len(original_pages) == 54 and len(journal) == 95
assert not any(x['source'] == 'seed2.1-card' for x in journal)
page = read(f'research/{NAME}/page-acquisition.json')
cards = read(f'research/{NAME}/card-acquisition.json')
rendered = read(f'research/{NAME}/rendered.json')
acquisition_rows = page['files'] + cards['PDFs']
for row in cards['cards']:
    acquisition_rows += row['files']
for row in rendered:
    files = sorted((R / '.references' / NAME / 'rendered' / row['name']).glob('page-*.png'))
    assert len(files) == row['rendered_pages']
    acquisition_rows += [{'path': p.relative_to(R).as_posix(), 'bytes': p.stat().st_size,
                          'sha256': sha(p), 'kind': 'PDF_page_render_locked_at_checkpoint'} for p in files]
assert len(acquisition_rows) == 320
check_records(acquisition_rows)
assert len({x['path'] for x in acquisition_rows}) == 320
all_disk = {p.relative_to(R).as_posix() for p in (R / '.references' / NAME).rglob('*') if p.is_file()}
assert all_disk == {x['path'] for x in acquisition_rows}
primary = [copy.deepcopy(x) for x in acquisition_rows if x.get('kind') in {'official_HTML', 'fresh_official_PDF'}]
assert len(primary) == 6
for row in primary:
    stem = Path(row['path']).stem
    if stem == 'seed2.0-fresh':
        row['reading_status_current'] = 'all_78_prose_appendix_pages_read_54_original_pages_viewed_embedded_code_not_fully_audited'
    elif stem == 'seed2.1-fresh':
        row['reading_status_current'] = 'cached_extracted_rendered_unread'
    else:
        row['reading_status_current'] = next(x['status'] for x in journal if x['source'] == stem)
derived = [x for x in acquisition_rows if x['path'] not in {r['path'] for r in primary}]
assert len(derived) == 314
preserved = {}
for label, path in [
    ('Lab159', 'research/belief-query-data-v1/lab-source-lock.json'),
    ('Lab158', 'research/two-counter-run-v1/lab-source-lock.json'),
    ('Lab157', 'research/warehouse-route-queue-v1/lab-source-lock.json'),
]:
    obj = read(path)
    preserved[label] = {'lock': path, 'files_checked': check_records(obj['files'])}
old = read('research/manifests/seed-modern-primary-v1.json')
preserved['previous_Seed_sources'] = check_records(old['sources'])
preserved['previous_Seed_derived'] = check_records(old['page_text_raw_and_renders'])
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 382
arithmetic = read(f'research/{NAME}/arithmetic-v1.json')
assert arithmetic['status'] == 'arithmetic_completed'
assert arithmetic['model_calls'] == arithmetic['upstream_case_executions'] == 0
assert sum(x['equal'] for x in arithmetic['results']['table_18_representation']) == 2
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
summary = {
    'date': '2026-10-26', 'checked_at': now, 'parent_commit': BASE,
    'stage_state': 'Seed2_0_reading_checkpoint_Seed2_1_pending',
    'journal_records': 95, 'Seed2_0_text_pages': text_pages,
    'Seed2_0_original_pages': original_pages, 'Seed2_0_figures_viewed': list(range(1, 20)),
    'Seed2_0_tables_viewed': list(range(1, 21)),
    'Seed2_1_text_pages_read': [], 'Seed2_1_original_pages_viewed': [],
    'rendered_pages': 151, 'new_model_card_prose_units': 1,
    'new_launch_article_body_units': 2, 'landing_page_text_units': 2,
    'new_full_research_paper_credit': 0, 'new_Datawhale_credit': 0,
    'full_embedded_source_code_audits': 0, 'new_video_playbacks': 0,
    'new_audio_listening': 0, 'new_agents': 0, 'model_calls': 0,
    'upstream_case_executions': 0, 'dependency_installs': 0, 'GPU_runs': 0,
    'paid_cloud_usage': 0, 'formal_content': 375, 'navigation': 7,
    'new_formal_pages': 0, 'public_release': False, 'whole_book_complete': False,
    'limits': ['Figure11 code screenshot not read line by line', 'No Lean file read or execution',
               'No independent specialist certification of scientific cases',
               'Landing-page visual column mapping and embedded media remain unchecked']
}
save(f'research/{NAME}/reading-summary.json', summary)
(R / f'research/reading/{NAME}.jsonl').write_bytes((D / 'reading-progress.jsonl').read_bytes())
manifest = {'date': '2026-10-26', 'parent_commit': BASE, 'primary_sources': primary,
            'derived_files': derived, 'primary_file_count': 6, 'derived_file_count': 314,
            'duplicate_version_mapping': cards['PDFs'], 'reading': summary,
            'reading_journal': f'research/reading/{NAME}.jsonl',
            'source_snapshots_committed': False}
save(f'research/manifests/{NAME}.json', manifest)
save(f'research/{NAME}/preservation-check.json', preserved)
acceptance = {
    'status': 'completed_reading_unit_and_evidence_checked_2_x_stage_incomplete',
    'parent_commit': BASE, 'reading': summary, 'source_hash_records_verified': 320,
    'source_versions_same_as_cached': True, 'preservation': preserved,
    'arithmetic': f'{NAME}/arithmetic-v1.json', 'original_counterexamples': 3,
    'site_rebuild_required_for_this_research_only_change': False,
    'formal_integration': False, 'Seed2_1_card_read': False,
    'whole_goal_complete': False, 'public_release': False,
    'next': f'{NAME}/adoption-next.md'
}
save('research/seed-2x-primary-acceptance-v1.json', acceptance)
paragraphs = [
    '**最新续作定位（Seed2.0阅读检查点）**：2026-10-26，Goal active，父b6f20e8f。2.0模型卡78页正文/附录、54页原图（19图20表）已读；两代发布文正文/落地页文字已读。2.1卡73页仍未读。详reading/seed-2x-primary-v1.md与seed-2x-primary-acceptance-v1.json；正式375正文+7导航不变。',
    '**实际检查**：95条逐项观察，6主源/314派生共320摘要核验；两PDF与旧缓存同版。3原创确定性反例和源算术完成，图文/进制/计分差异照实保留。旧Lab159/158/157共128/287/228文件及45旧源/97派生保持；0新模型或上游案例执行。',
    '**直接下一与边界**：按seed-2x-primary-v1/adoption-next.md从2.1第一页继续，再2.x教学候选/必要原创设计、其余Seed分支与全家族17方向/Datawhale逐篇和最终公开验收。图11细代码未逐行核、视频未播、专业案例未认证、Lean未核；0新论文全文/Datawhale/安装/GPU/代理/听核/云费。私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    old_bytes = (D / 'before' / rel).read_bytes()
    p = R / rel
    assert p.read_bytes() == old_bytes
    text = old_bytes.decode('utf-8')
    newline = '\r\n' if '\r\n' in text else '\n'
    at = text.index(newline) + len(newline)
    block = newline + (newline * 2).join('> ' + x for x in paragraphs) + newline * 2
    p.write_bytes((text[:at] + block + text[at:]).encode('utf-8'))
rel = 'research/implementation-log.md'
old_bytes = (D / 'before' / rel).read_bytes()
assert (R / rel).read_bytes() == old_bytes
block = '\r\n\r\n## 2026-10-26：Seed2.0正文附录与2.x版本核对\r\n\r\n' + '\r\n'.join('- ' + x for x in paragraphs) + '\r\n'
(R / rel).write_bytes(old_bytes + block.encode('utf-8'))
# Replace only the Seed family JSON object, preserving bytes of all other entries.
rel = 'research/model-source-inbox.json'
old_bytes = (D / 'before' / rel).read_bytes()
assert (R / rel).read_bytes() == old_bytes
text = old_bytes.decode('utf-8')
obj = json.loads(text)
seed = next(x for x in obj['families'] if x['family'] == 'Seed')
previous = copy.deepcopy(seed)
seed['state'] = 'Seed2_0_card_prose_and_figures_read_Seed2_1_card_unread_other_branches_pending'
seed['next'] = '按seed-2x-primary-v1/adoption-next.md读2.1的73页正文原图，再2.x候选与必要实验设计；其余全家族17方向/Datawhale逐篇及最终公开验收保持。'
seed['entries'][0]['next'] = '早期Thinking、Seed-OSS及1.6/1.8正式组已核；2.0正文附录阅读完成，直接2.1，再其余分支和全书。'
seed['entries'][2]['state'] = 'Seed1_6_1_8_formal_checked_Seed2_0_prose_read_Seed2_1_cached_unread'
seed['entries'][2]['next'] = '2.0的78页文字/54页原图已读；2.1的73页仍未读，继续核ProgramBench三元指标、工具条件和GUI联合训练，再定教学增量。'
seed['reading_records'] += [f'reading/{NAME}.md', f'reading/{NAME}.jsonl']
seed['seed_2x_reading_checkpoint'] = {
    'reading': f'reading/{NAME}.md', 'manifest': f'manifests/{NAME}.json',
    'acceptance': 'seed-2x-primary-acceptance-v1.json', 'Seed2_0_text_pages': 78,
    'Seed2_0_original_pages': 54, 'Seed2_1_text_pages_read': 0,
    'journal_records': 95, 'primary_files': 6, 'derived_files': 314,
    'new_model_card_prose_units': 1, 'new_full_research_paper_credit': 0,
    'new_Datawhale_credit': 0, 'model_calls': 0, 'formal_integration': False,
    'family_complete': False, 'public_release': False
}
needle = '"family": "Seed"'
pos = text.index(needle)
start = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[start:])
assert decoded == previous
old_block = text[start:start + length]
newline = '\r\n' if '\r\n' in old_block else '\n'
prefix = text[text.rfind('\n', 0, start) + 1:start]
assert not prefix.strip()
formatted = json.dumps(seed, ensure_ascii=False, indent=2)
lines = formatted.splitlines()
replacement = lines[0] + newline + newline.join(prefix + line for line in lines[1:])
new_text = text[:start] + replacement + text[start + length:]
assert json.loads(new_text) == obj
(R / rel).write_bytes(new_text.encode('utf-8'))
print(json.dumps({'sealed_reading': summary, 'preservation': preserved}, ensure_ascii=False, indent=2))
