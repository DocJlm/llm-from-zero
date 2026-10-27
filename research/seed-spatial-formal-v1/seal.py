"""Seal only observed local acceptance; preserve the active whole-book goal."""
from pathlib import Path
import copy, datetime, hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
BASE = 'b360a956fab3ba7ea3a901fa47f34328ce9722e8'

def read(p):
    return json.loads(p.read_bytes())

def local(name):
    return read(D / name)

def save(p, value):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')

def rec(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=R)

assert git('rev-parse', 'HEAD').decode().strip() == BASE
assert not git('diff', '--cached', '--name-only').strip()
assert not git('ls-files', '--', '.references').strip()
for name in ['companion-run-v4', 'controls-v2', 'package-v4', 'catalog-v1', 'content-v2',
             'reference-v1', 'tests-v1', 'spatial-tests-v1', 'build-v1', 'build-v2',
             'design-v2', 'preservation-v2', 'download-v2']:
    assert local(name + '.status.json')['exit_code'] == 0, name
tests = (D / 'tests-v1.log').read_text('utf8')
assert '# tests 483' in tests and '# pass 483' in tests and '# fail 0' in tests
c = local('content-check-v2.json')
assert c['passed'] and c['markdown_files'] == 416 and c['answers'] == 24 and c['strict_formulas'] == 10
assert sum(x['sections'] for x in c['pages']) == 46
for row in c['pages']:
    assert rec(R / row['file']) == {'path': row['file'], 'bytes': row['bytes'], 'sha256': row['sha256']}
reference = local('reference-check.json')
assert reference['passed'] and reference['camera_convention_cases'] == 90
assert reference['reconstruction_cases'] == 45 and reference['AUC_cases'] == 12
assert reference['companion_groups'] == 18 and reference['published_numeric_cells'] == 498
controls = local('companion-controls-v2.json')
assert controls['passed'] and len(controls['tampered_record_cases']) == 13
assert controls['overwrite_refused_without_changes'] and controls['disabled_assertions_refused_before_output']
layouts = [local(f'browser-layout-{i}-v2.json') for i in range(4)]
assert all(x['passed'] for x in layouts) and sum(x['layout_combinations'] for x in layouts) == 32
assert sum(x['answers_opened'] for x in layouts) == 24 and sum(x['bookmarks_restored'] for x in layouts) == 4
interaction = local('browser-interactions-v3.json')
assert interaction['passed'] and interaction['keyboard_table']['left'] > 0
reader = local('browser-reader-v3.json')
assert reader['passed'] and len(reader['search_queries']) == 4 and len(reader['crosslinks']) == 9
assert len(reader['anchors']) == 2 and all(0 <= x['top'] < 280 for x in reader['anchors'])
assert reader['favorites'] == 4 and reader['downloads'] == reader['code_copies'] == 1
visual = local('browser-visual-v2.json')
assert visual['passed'] and visual['contrast_cases'] == 82 and visual['widget_layout_combinations'] == 16
assert local('browser-detail-shots-v2.json')['passed']
final = local('browser-final-v1.json')
assert final['passed'] and final['unexplained_failures'] == 0
assert not any(final['audit'][key] for key in ['errors', 'consoleErrors', 'consoleWarnings'])
assert local('preview-closure-v2.json')['passed']
assert "Browser 'seedspatial' closed" in (D / 'browser-close-v2.log').read_text('utf8')
package = local('package-check-v4.json')
download = local('download-check-v2.json')
assert package['passed'] and package['members'] == 17 and package['isolated_restore_and_fresh_run_passed']
assert package['sha256'] == '4bb9b235773e26af9b8862b7d8724a0c2bfd233f184425a91ba4b5723e492190'
assert download['passed'] and len(download['files']) == 4
assert all(x['sha256'] == package['sha256'] for x in download['files'])
assert download['http']['sha256'] == package['sha256']
pres = local('preservation-check-v2.json')
assert pres['passed'] and pres['old_Lab_index_records'] == 6381
assert [x['records'] for x in pres['sources']] == [199, 39]
assert pres['old_Lab_root_exact'] == 43 and pres['old_Lab_READMEs_append_only'] == 2
assert pres['theme_index_unchanged'] and pres['route_local_widget_imports']
assert local('design-check.json')['passed']
vr = local('visual-review.json')
assert vr['passed'] and vr['final_valid_views'] >= 8
for row in vr['files']:
    assert rec(R / row['path']) == {key: row[key] for key in ['path', 'bytes', 'sha256']}
pngs = sorted((R / 'output/playwright' / N).rglob('*.png'))
L = R / 'labs/155-doorway-world/seed-spatial-v1'
for name in ['mechanisms.json', 'mechanisms.log', 'summary.json']:
    assert (L/'reference-run'/name).read_bytes() == (D/'reference-before-design-v2'/name).read_bytes()
for name in ['common.py', 'verify_saved.py', 'checks_mechanisms.py', 'expected-mechanisms.json']:
    import zipfile
    with zipfile.ZipFile(D/'package-v2/seed-spatial-v1.zip') as z:
        assert z.read(name) == (L/name).read_bytes(), name

next_step = '按seed-spatial-formal-v1/adoption-next.md先核Seed系统分支既有阅读与采用需要，再接Mistral/Ministral等尚缺家族；继续17方向、Datawhale逐篇阅读及整书终验。'
summary = {
    'date': '2026-10-27', 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': BASE, 'previous_goal_turn': 'progress', 'goal_status': 'active',
    'status': 'four_pages_two_interactions_original_companion_and_incremental_design_locally_verified',
    'new_formal_pages': 4, 'new_interactions': 2, 'formal_content': 409, 'navigation': 7,
    'sections': 46, 'answers': 24, 'strict_formulas': 10, 'local_body_links': 20,
    'old_catalog_entries_preserved': 412, 'new_paper_reading_credit': 0, 'new_Datawhale_reading_credit': 0,
    'adopted_reports': 3, 'adopted_report_pages': 74, 'adopted_distinct_code_lines': 9255,
    'finite_groups': 18, 'published_selected_numeric_cells': 498, 'all_tables_transcribed': False,
    'Python_JS_independent_cases': 147, 'tamper_rejections': 13, 'overwrite_refused': True,
    'disabled_assertions_refused': True, 'isolated_restore_and_fresh_run': True,
    'package_sha256': package['sha256'], 'package_bytes': package['bytes'], 'package_members': 17,
    'browser_HTTP_download_identical': True, 'node_tests': 483, 'new_node_tests': 8,
    'final_production_build': 'build-v2', 'final_layout_combinations': 32,
    'passed_layout_checks_executed_total': 64, 'final_widget_layout_combinations': 16,
    'reader_font_px': 22, 'widget_table_font_px': 19.8, 'bookmarks_restored': 4,
    'search_queries': 4, 'crosslinks': 9, 'anchors': 2, 'contrast_cases': 82,
    'screenshots_generated': len(pngs), 'screenshots_actually_viewed': vr['actually_viewed_count'],
    'final_valid_screenshots_viewed': vr['final_valid_views'],
    'source_records_rehashed': [199, 39], 'old_locked_files_rehashed': pres['old_locks_rehashed'],
    'old_Lab_root_exact': 43, 'old_Lab_READMEs_append_only': 2, 'old_Lab_index_records': 6381,
    'ignored_weights_rehashed': False, 'theme_index_unchanged': True, 'new_widgets_route_local': True,
    'B1_B2_B3_C_D_incremental_design_complete': True, 'new_training_entrypoints_implemented': False,
    'model_calls': 0, 'pretrained_weights_loaded': 0, 'training_runs': 0, 'GPU_runs': 0,
    'upstream_code_execution_this_batch': 0, 'new_dependency_installs': 0, 'paid_cloud_usage': 0,
    'new_agents': 0, 'new_audio_listening_credit': 0, 'new_dynamic_media_viewing_credit': 0,
    'local_functional_acceptance': True, 'cross_page_anchor_issue_fixed': True,
    'current_batch_runtime_errors': 0, 'current_batch_hydration_warnings': 0,
    'prior_whole_book_hydration_warning_open': True, 'whole_book_performance_gate_complete': False,
    'large_chunk_warning_preserved': True, 'source_anomalies_resolved': False,
    'family_complete': False, 'public_release': False, 'whole_goal_complete': False, 'next': next_step,
    'limits': [
        'Reuses three reports and pinned source reading; no additional full-reading credit.',
        'Selected numeric fixtures and original finite arithmetic are not neural model benchmark reproduction.',
        'B1/B2/B3/C/D are complete designs; new training and distributed entrypoints are unimplemented.',
        'Overlapping browser-reader-v1 and detail-shots-v1 are excluded from acceptance.',
        'Dev validation was not counted as clean final production validation.',
        'Prior hydration, performance, remaining content and public release gates remain open.'
    ]
}
save(D/'final-evidence.json', summary)
save(D/'anchor-loading-validation.json', {'passed': True, 'change': local('anchor-loading-change.json'),
    'final_production_build': 'build-v2', 'reader_result': 'browser-reader-v3.json',
    'anchors': reader['anchors'], 'no_timer_or_forced_scroll_added': True,
    'old_global_reading_progress_unchanged': True})
save(R/'research/seed-spatial-formal-acceptance-v1.json', {
    'passed_bounded_local_acceptance': True, 'summary': summary, 'reading': f'reading/{N}.md',
    'evidence': f'{N}/final-evidence.json', 'formal_lock': f'{N}/formal-lock.json',
    'next': f'{N}/adoption-next.md', 'public_release': False, 'whole_goal_complete': False})
subprocess.run([str(R/'.venv-resolution/Scripts/python.exe'), '-B', '-X', 'utf8', str(D/'write-records.py')], check=True)

paragraphs = [
    '**最新续作定位（Seed空间正式接入）**：2026-10-27，Goal active，父b360a956。空间家族、Seed3D1.0、Seed3D2.0、Depth Anything 3四正式页、两个交互、独立CPU包及Lab154/155完整增量设计局部验收。409正文+7导航，46节24答案10公式；复用三报告74页与9255行去重源码，新增论文/Datawhale信用0。',
    '**实际检查与保全**：483测试、最终build-v2、32最终明暗/四宽度/22px布局、82对比度、4搜索/收藏/进度、9跨链和2锚点、复制与实际下载通过。18组有限核查、498所选数值、147跨语言算术、13篡改拒绝、17成员ZIP隔离重跑；199+39来源及6381旧Lab索引保全，43根文件精确、2README只追加。跨页锚点以页面内直接导入修复，重叠浏览器失败轮排除。新训练入口仍设计，0模型/训练/GPU/云费/代理。',
    '**直接下一步**：'+next_step+' 当前批无页面运行错误，旧hydration原因与大chunk性能门继续；私有push不是完整首版验收。详reading/seed-spatial-formal-v1.md与seed-spatial-formal-acceptance-v1.json。'
]
maintenance = []
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    old = (D/'before'/rel).read_bytes()
    assert (R/rel).read_bytes() == old
    at = old.index(b'\n') + 1
    addition = ('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()
    (R/rel).write_bytes(old[:at]+addition+old[at:])
    assert (R/rel).read_bytes() == old[:at]+addition+old[at:]
    maintenance.append({'file': rec(R/rel), 'all_old_bytes_preserved': True})
rel = 'research/implementation-log.md'
old = (D/'before'/rel).read_bytes()
assert (R/rel).read_bytes() == old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed空间四页、两交互与完整增量实验设计\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
maintenance.append({'file': rec(R/rel), 'all_old_bytes_preserved': (R/rel).read_bytes().startswith(old)})
rel = 'research/model-source-inbox.json'
raw = (D/'before'/rel).read_bytes()
assert (R/rel).read_bytes() == raw
text = raw.decode()
obj = json.loads(text)
seed = next(x for x in obj['families'] if x['family'] == 'Seed')
before = copy.deepcopy(seed)
seed['state'] = 'spatial_four_formal_pages_two_interactions_companion_incremental_design_locally_verified'
seed['last_checked'] = '2026-10-27'
seed['next'] = next_step
entry = next(x for x in seed['entries'] if x['name'] == 'Seed3D与空间重建')
entry['state'] = 'fixed_reports_adopted_code_formal_pages_interactions_and_design_locally_verified'
entry['next'] = next_step
seed['reading_records'] += [f'reading/{N}.md']
key = 'seed_spatial_formal_checkpoint'
assert key not in seed
seed[key] = {'reading': f'reading/{N}.md', 'acceptance': 'seed-spatial-formal-acceptance-v1.json',
    'evidence': f'{N}/final-evidence.json', 'formal_lock': f'{N}/formal-lock.json',
    'pages': 4, 'interactions': 2, 'finite_groups': 18, 'selected_numeric_cells': 498,
    'formal_content': 409, 'new_reading_credit': 0, 'incremental_design_complete': True,
    'new_model_runs': 0, 'local_functional_acceptance': True, 'family_complete': False, 'public_release': False}
pos = text.index('"family": "Seed"')
a = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[a:])
assert decoded == before
block = text[a:a+length]
nl = '\r\n' if '\r\n' in block else '\n'
prefix = text[text.rfind('\n', 0, a)+1:a]
assert not prefix.strip()
lines = json.dumps(seed, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0]+nl+nl.join(prefix+x for x in lines[1:])
new = text[:a]+replacement+text[a+length:]
assert json.loads(new) == obj and new[:a] == text[:a] and new[a+len(replacement):] == text[a+length:]
restored = copy.deepcopy(seed)
for k in ['state', 'last_checked', 'next', 'reading_records']:
    restored[k] = before[k]
del restored[key]
old_entry = next(x for x in before['entries'] if x['name'] == entry['name'])
new_entry = next(x for x in restored['entries'] if x['name'] == entry['name'])
for k in ['state', 'next']:
    new_entry[k] = old_entry[k]
assert restored == before
(R/rel).write_bytes(new.encode())
maintenance.append({'file': rec(R/rel), 'bytes_outside_Seed_preserved': True,
                    'other_entries_and_previous_checkpoints_preserved': True})
save(D/'maintenance-check.json', {'passed': True, 'files': maintenance})
files = [R/x['file'] for x in c['pages']] + [R/p for p in pres['append_only']]
files += [R/'docs/.vitepress/theme'/p for p in ['data/catalog.json', 'components/SpatialCameraLab.vue',
    'components/SpatialEvaluationLab.vue', 'components/seed-spatial-lab.css', 'utils/seed-spatial.mjs']]
files += [R/'tests/seed-spatial.test.mjs', R/'docs/public/labs/seed-spatial/seed-spatial-v1.zip']
files += sorted(p for p in L.rglob('*') if p.is_file())
assert len(files) == len(set(files)) == 36
evidence = [p for p in sorted(D.iterdir()) if p.is_file() and p.suffix in ['.json', '.log', '.py', '.js', '.mjs', '.md', '.ps1']
            and p.name not in ['formal-lock.json', 'seal-v1.log']]
evidence += [R/f'research/reading/{N}.md', R/'research/seed-spatial-formal-acceptance-v1.json', R/f'research/manifests/{N}.json']
save(D/'formal-lock.json', {'files': [rec(p) for p in files], 'screenshots': [rec(p) for p in pngs],
    'evidence_files': [rec(p) for p in evidence], 'maintenance_files': [rec(R/p) for p in [
    'HANDOFF.md', 'research/first-edition-remaining-20261021.md', 'research/implementation-log.md', 'research/model-source-inbox.json']]})
print(json.dumps({'passed': True, 'formal_content': 409, 'tests': 483, 'layouts': 32,
                  'locked_formal_files': len(files), 'public_release': False, 'whole_goal_complete': False}))
