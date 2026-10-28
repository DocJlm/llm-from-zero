from pathlib import Path
import copy
import datetime
import hashlib
import json
import subprocess

D = Path(__file__).resolve().parent
R = D.parents[1]
N = D.name
LAB = R / 'labs/162-revision-ledger'


def read(p):
    return json.loads(p.read_bytes())


def rec(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(R).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def save(p, obj):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')


def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=R)


start = read(D / 'start.json')
pres = read(D / 'preservation-check.json')
ref = read(D / 'reference-check.json')
package = read(D / 'package-check.json')
controls = read(D / 'controls-check.json')
manifest = read(R / f'research/manifests/{N}.json')
assert git('rev-parse', 'HEAD').decode().strip() == start['parent_commit']
assert not git('diff', 'HEAD', '--name-only').strip()
assert not git('diff', '--cached', '--name-only').strip()
for label in ['generate-v1', 'bootstrap-v1', 'package-v1', 'controls-v1', 'preservation-v1']:
    status = read(D / (label + '.status.json'))
    assert status['exit_code'] == 0
    if 'script_sha256' in status:
        assert rec(R / status['script'])['sha256'] == status['script_sha256']
assert pres['passed'] and pres['old_sources_preserved'] == 632
assert pres['new_Lab_files'] == 20 and pres['BCD_design_suffix_byte_equal']
assert ref['passed'] and ref['all_artifacts_below_GitHub_100MB']
assert not ref['semantic_bootstrap']['frozen_identity_checked']
assert package['passed'] and package['archive_contents_byte_verified']
assert package['zip_members'] == 21 and package['lab_files'] == 20
assert all(x['exit_code'] == 0 for x in package['isolated_commands'])
assert len(package['all_six_artifacts_byte_equal']) == 6
verified = package['independent_verification']
assert verified['passed'] and verified['frozen_identity_checked']
assert (verified['worlds'], verified['cases'], verified['predictions'], verified['metric_rows'], verified['four_view_groups']) == (1024, 32768, 131072, 288, 16)
assert controls['passed'] and controls['CLI_negative_controls'] == 3
assert all(x['exit_code'] == 1 for x in controls['checks'])
assert controls['metric_probe_updated_both_manifest_and_anchor'] and controls['semantic_recalculation_rejected_corruption']
assert controls['all_changed_sandbox_bytes_restored'] and not controls['production_lab_modified']
assert read(D / 'tests-first.json')['unittest_tests'] == 9
assert b'Ran 9 tests' in (D / 'package-command-1.stderr.txt').read_bytes()
for x in manifest['lab_files'] + [manifest['archive'], manifest['design_baseline']]:
    assert rec(R / x['path']) == x
assert {p.relative_to(R).as_posix() for p in LAB.rglob('*') if p.is_file()} == {x['path'] for x in manifest['lab_files']}
for name, rel in [('docs', 'docs/zh-cn'), ('labs', 'labs')]:
    assert git('ls-files', '-s', '-z', '--', rel) == (D / (name + '-index.bin')).read_bytes()
for rel in start['before_files']:
    assert (R / rel).read_bytes() == (D / 'before' / rel).read_bytes()

journal_items = [
    ('labs/162-revision-ledger/DESIGN.md', 'original_design_implemented_A_BCD_preserved', 'A由设计落实为完整包；B/C/D从CPU小网络标题至文末与原设计逐字节一致，训练入口未实现。'),
    ('labs/162-revision-ledger/corpus.py', 'original_implementation', '1024唯一世界按规范SHA分割；四视图同世界不跨split，NOTE随机流不接收答案，V3全部禁止训练。'),
    ('labs/162-revision-ledger/verify_saved.py', 'original_independent_logic', '另用整数语法与集合差oracle，逐题核世界/四视图/预测及统计；不导入生成器、规则或生产统计器。逻辑独立不等于新增独立审阅代理。'),
    ('research/revision-ledger-cpu-v1/reference-check.json', 'actual_full_run', '32768完整案例、131072规则输出；先全量语义bootstrap再冻结expected，bootstrap未查冻结身份的状态如实保留。'),
    ('research/revision-ledger-cpu-v1/package-check.json', 'actual_isolated_reproduction', '21成员ZIP校验后隔离解压；9测试、生成、严格核验均exit0，六份产物逐字节相同，仅同CPython版本实证。'),
    ('research/revision-ledger-cpu-v1/controls-check.json', 'actual_negative_controls', '三CLI预期拒绝；即使同步改写metrics哈希及anchor仍被语义重算拒绝，隔离文件已恢复，正式Lab不变。'),
    ('research/revision-ledger-cpu-v1/preservation-check.json', 'actual_preservation', '旧632来源和正式/研究锁、423MD与67198旧Lab索引保全，新Lab20文件；没有新增论文或Datawhale已读信用。'),
]
journal_path = R / f'research/reading/{N}.jsonl'
with journal_path.open('x', encoding='utf8', newline='\n') as f:
    for i, (rel, state, observation) in enumerate(journal_items, 1):
        row = dict(id=f'revision-cpu-{i:02d}', **rec(R / rel), state=state, observation=observation,
                   new_primary_read_credit=0, new_paper_credit=0, Datawhale_read_credit=0)
        f.write(json.dumps(row, ensure_ascii=False) + '\n')

next_step = '按revision-ledger-cpu-v1/adoption-next.md接通用Mistral家族、原文带读、修订单实验三正式页及聚焦交互和真实ZIP下载验收，再续Magistral及整书其余方向/阅读/终验。'
summary = {
    'date': '2026-10-29', 'sealed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': start['parent_commit'], 'goal_status': 'active',
    'status': 'complete_CPU_A_package_accepted_formal_integration_pending',
    'journal_records': len(journal_items), 'new_papers': 0, 'Datawhale_full_read_credit': 0,
    'new_upstream_code_read_credit': 0, 'new_primary_sources': 0, 'cumulative_Mistral_sources': 632,
    'lab': 'labs/162-revision-ledger', 'lab_files': 20, 'source_and_documentation_files': 13,
    'frozen_anchor_files': 1, 'reference_artifacts': 6,
    'worlds': verified['worlds'], 'cases': verified['cases'], 'predictions': verified['predictions'],
    'metric_rows': verified['metric_rows'], 'four_view_summary_rows': verified['four_view_groups'],
    'counterfactuals': verified['counterfactuals'], 'unittest_methods': 9,
    'explicit_invalid_input_answer_JSON_subcases': 19, 'CLI_negative_controls': 3,
    'package': package['zip'], 'archive_members': 21, 'isolated_artifacts_byte_equal': 6,
    'BCD_design_suffix_byte_equal': True, 'BCD_training_entrypoints_implemented': False,
    'pretrained_weights_loaded': 0, 'model_forwards': 0, 'training_steps': 0, 'GPU_calls': 0,
    'new_agents': 0, 'cloud_cost': 0, 'dependency_installs': 0, 'new_audio_listening': 0,
    'old_docs_unchanged': 423, 'old_Lab_index_records_unchanged': 67198,
    'Lab_index_records_after_staging_expected': 67218, 'formal_content': 416, 'navigation': 7,
    'new_formal_pages': 0, 'site_builds': 0, 'formal_web_integration': False,
    'whole_family_complete': False, 'whole_goal_complete': False, 'public_release': False,
    'old_hydration_cause_resolved': False, 'whole_book_performance_gate_complete': False,
    'next': next_step,
}
save(D / 'summary.json', summary)
save(R / 'research/revision-ledger-cpu-acceptance-v1.json', {
    'bounded_CPU_A_package_acceptance': True, 'summary': summary,
    'manifest': f'manifests/{N}.json', 'journal': f'reading/{N}.jsonl', 'report': f'reading/{N}.md',
    'reference': f'{N}/reference-check.json', 'package': f'{N}/package-check.json',
    'controls': f'{N}/controls-check.json', 'preservation': f'{N}/preservation-check.json',
    'neural_training_acceptance': False, 'formal_integration': False, 'full_book_acceptance': False,
})

paragraphs = [
    '**最新续作定位（修订单CPU包）**：2026-10-29，Goal active，父2cb43944。Lab162完整A包落地：1024世界/32768案例，131072规则输出、288统计行与16四视图汇总独立重算；13源/说明+冻结expected+6参考产物共20文件，新论文/Datawhale/上游代码阅读信用0。',
    '**实际检查与保全**：9测试含19显式非法子例、3CLI负控通过；同步伪造统计manifest与anchor仍被语义重算拒绝。21成员ZIP隔离解压/重生成/严格核验，六产物逐字节相同。B/C/D原设计后缀字节保留，训练入口未实现。旧632来源、423MD/67198旧Lab索引与正式锁保全，新增20Lab文件后索引67218；416正文+7导航不变。',
    '**直接下一步**：' + next_step + ' 本批0模型前向/训练/GPU/安装/新代理/云费/新试听/构建，尚未接正式网页。私有备份不等于首版验收，旧hydration/大chunk性能门继续。详reading/revision-ledger-cpu-v1.md与revision-ledger-cpu-acceptance-v1.json。',
]
maintenance = []
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    old = (D / 'before' / rel).read_bytes()
    at = old.index(b'\n') + 1
    addition = ('\n' + '\n\n'.join('> ' + x for x in paragraphs) + '\n\n').encode()
    new = old[:at] + addition + old[at:]
    assert new[:at] + new[at + len(addition):] == old
    (R / rel).write_bytes(new)
    maintenance.append(rec(R / rel))
rel = 'research/implementation-log.md'
old = (D / 'before' / rel).read_bytes()
(R / rel).write_bytes(old + ('\n\n## 2026-10-29：修订单完整CPU自足实验包\n\n' + '\n'.join('- ' + x for x in paragraphs) + '\n').encode())
assert (R / rel).read_bytes().startswith(old)
maintenance.append(rec(R / rel))

rel = 'research/model-source-inbox.json'
text = (D / 'before' / rel).read_bytes().decode()
obj = json.loads(text)
family = next(x for x in obj['families'] if x['family'] == 'Mistral/Ministral')
before = copy.deepcopy(family)
family['state'] = 'modern_small_formal_accepted_general_CPU_A_accepted_formal_pending'
family['last_checked'] = '2026-10-29'
family['next'] = next_step
entry = next(x for x in family['entries'] if x['name'] == 'Small、Medium、Large通用与混合推理路线')
entry['state'] = 'primary_cards_native_paths_and_complete_CPU_A_accepted_formal_pending'
entry['next'] = next_step
family['reading_records'] += [f'reading/{N}.md', f'reading/{N}.jsonl']
key = 'general_revision_cpu_checkpoint'
assert key not in family
family[key] = {
    'manifest': f'manifests/{N}.json', 'acceptance': 'revision-ledger-cpu-acceptance-v1.json',
    'lab': 'labs/162-revision-ledger', 'worlds': 1024, 'cases': 32768, 'predictions': 131072,
    'metric_rows': 288, 'lab_files': 20, 'archive_members': 21,
    'isolated_six_artifacts_byte_equal': True, 'neural_training_implemented': False,
    'formal_integration': False, 'family_complete': False,
}
pos = text.index('"family": "Mistral/Ministral"')
a = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[a:])
assert decoded == before
block = text[a:a + length]
nl = '\r\n' if '\r\n' in block else '\n'
prefix = text[text.rfind('\n', 0, a) + 1:a]
lines = json.dumps(family, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0] + nl + nl.join(prefix + x for x in lines[1:])
new = text[:a] + replacement + text[a + length:]
assert json.loads(new) == obj
restore = copy.deepcopy(family)
for k in ['state', 'last_checked', 'next', 'reading_records']:
    restore[k] = before[k]
del restore[key]
for e in restore['entries']:
    if e['name'] == entry['name']:
        previous = next(x for x in before['entries'] if x['name'] == e['name'])
        for k in ['state', 'next']:
            e[k] = previous[k]
assert restore == before
assert new[:a] == text[:a] and new[a + len(replacement):] == text[a + length:]
(R / rel).write_bytes(new.encode())
maintenance.append(rec(R / rel))
save(D / 'maintenance-check.json', {
    'passed': True, 'files': maintenance, 'prior_content_bytes_preserved': True,
    'other_families_and_prior_checkpoints_preserved': True,
})
excluded = {'check-lock.json', 'seal-v1.stdout.txt', 'seal-v1.stderr.txt', 'seal-v1.status.json'}
files = [p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
files += [journal_path, R / f'research/reading/{N}.md', R / f'research/manifests/{N}.json', R / 'research/revision-ledger-cpu-acceptance-v1.json']
save(D / 'check-lock.json', {'files': [rec(p) for p in files] + maintenance, 'lab_files': manifest['lab_files']})
print(json.dumps({'passed': True, 'research_and_maintenance_locked': len(files) + len(maintenance),
                  'lab_files_locked': len(manifest['lab_files']), 'goal_status': 'active'}))
