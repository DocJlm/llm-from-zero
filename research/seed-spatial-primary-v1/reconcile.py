"""Repair four stale integration statements and advance only the Seed intake object."""
from pathlib import Path
import copy, hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
BASE = '2b2fede6cbcd333c2988b063dfc9a90115abb5c4'

def read(p):
    return json.loads(p.read_bytes())

def record(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

def save(p, value):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')

assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R).decode().strip() == BASE
for rel in read(D / 'start.json')['before_files']:
    assert (R / rel).read_bytes() == (D / 'before' / rel).read_bytes(), rel
for label in ['hunyuan-3d', 'hunyuan-world']:
    assert read(R / f'research/{label}-formal-acceptance-v1.json')['passed_formal_local_acceptance']
for slug in ['star-surface', 'doorway-world']:
    assert (R / f'docs/zh-cn/labs/{slug}.md').is_file()

repairs = {
    'labs/154-star-surface/README.md': [
        ('；正式实验页和交互尚未集成，完整大训练未执行。',
         '；[正式实验页](../../docs/zh-cn/labs/star-surface.md)和交互已于2026-10-25通过本地验收，完整大训练未执行。'),
        ('当前结果未进入正式站点；完整运行合同与逐视图对照已补齐，下一步把实验与混元三维五篇候选共同集成。',
         '当前结果、完整运行合同及逐视图对照已与混元三维专题共同接入本地正式站点，见[2026-10-25验收记录](../../research/hunyuan-3d-formal-acceptance-v1.json)。页面集成不改变短训练的失败诊断，也不代表完整训练或整书公开验收。'),
    ],
    'labs/155-doorway-world/README.md': [
        ('；正式网页仍待集成，多卡训练运行时尚未实现。',
         '；[正式实验页](../../docs/zh-cn/labs/doorway-world.md)和交互已于2026-10-25通过本地验收，多卡训练运行时尚未实现。'),
        ('完整对象队列、多seed汇总和CPU至多GPU执行设计已接入运行说明；下一步进入正式读者页与交互验收。',
         '完整对象队列、多seed汇总和CPU至多GPU执行设计已接入运行说明；正式读者页与交互已于2026-10-25通过[本地验收](../../research/hunyuan-world-formal-acceptance-v1.json)。'),
    ],
}
prepared = {}
for rel, pairs in repairs.items():
    old = (R / rel).read_bytes()
    new = old
    for before, after in pairs:
        assert new.count(before.encode()) == 1, (rel, before)
        new = new.replace(before.encode(), after.encode(), 1)
    reverse = new
    for before, after in reversed(pairs):
        reverse = reverse.replace(after.encode(), before.encode(), 1)
    assert reverse == old
    prepared[rel] = new

next_step = '按seed-spatial-primary-v1/adoption-next.md核读固定DA3坐标/尺度/评估及输入输出源码，再制作空间家族、两代Seed3D和DA3四正式页、聚焦交互及Lab154/155增量设计；三报告不重复记阅读信用。'
paragraphs = [
    '**最新续作定位（Seed空间原文）**：2026-10-27，Goal active，父2b2fede6。Seed3D1.0 v1、2.0 v1及DA3 v1三报告74页全文/附录已读，实际看44原页，覆盖36编号图14编号表所在页。3博客280行，DA3项目页及固定仓库README/LICENSE另记；49条观察，Datawhale新增0。详reading/seed-spatial-primary-v1.md与seed-spatial-primary-acceptance-v1.json。',
    '**实际核查与保全**：14组标准库有限核查、498所选数值通过；DA3逐项相对改善复算44.3/25.1，家族18/20与Giant17/20分开，摘要/坐标/表格差异保留未知。199源及派生文件有校验值，镜像不重复计信用；两Lab README四处旧集成状态纠正，6379其他Lab索引记录、412MD、41字体正式文件及40声音正式文件保全。0模型/训练/GPU/云费/上游代码执行/代理/试听/动态观看/安装/构建/预览。',
    '**直接下一步**：' + next_step + ' 405正文+7导航不变，正式整合未完成。其余家族/17方向/Datawhale、旧hydration原因/大chunk性能与公开终验继续；私有push不是首版验收。',
]
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    old = (R / rel).read_bytes()
    at = old.index(b'\n') + 1
    inserted = ('\n' + '\n\n'.join('> ' + s for s in paragraphs) + '\n\n').encode()
    prepared[rel] = old[:at] + inserted + old[at:]
rel = 'research/implementation-log.md'
prepared[rel] = (R / rel).read_bytes() + ('\n\n## 2026-10-27：Seed空间三报告、数字与既有实验状态核对\n\n' + '\n'.join('- ' + s for s in paragraphs) + '\n').encode()

rel = 'research/model-source-inbox.json'
raw = (R / rel).read_bytes()
text = raw.decode()
obj = json.loads(text)
seed = next(x for x in obj['families'] if x['family'] == 'Seed')
before_seed = copy.deepcopy(seed)
seed['state'] = 'spatial_three_primary_reports_read_finite_checked_code_adoption_before_formal'
seed['last_checked'] = '2026-10-27'
seed['next'] = next_step
entry = next(x for x in seed['entries'] if x['name'] == 'Seed3D与空间重建')
entry['state'] = 'Seed3D1_0_2_0_DA3_full_reports_read_selected_numeric_checks_passed_formal_pending'
entry['next'] = next_step
seed['reading_records'] += [f'reading/{N}.md', f'reading/{N}.jsonl']
key = 'seed_spatial_primary_checkpoint'
assert key not in seed
seed[key] = {'reading': f'reading/{N}.md', 'manifest': f'manifests/{N}.json',
             'acceptance': 'seed-spatial-primary-acceptance-v1.json', 'reports': 3, 'report_pages': 74,
             'original_pages_viewed': 44, 'finite_groups': 14, 'selected_numeric_cells': 498,
             'repository_read_scope': 'README and LICENSE only; tree is discovery, implementation still unread',
             'Lab154_155_reused': True, 'README_state_repairs': 4,
             'formal_integration': False, 'family_complete': False, 'public_release': False}
pos = text.index('"family": "Seed"')
start = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[start:])
assert decoded == before_seed
block = text[start:start + length]
nl = '\r\n' if '\r\n' in block else '\n'
prefix = text[text.rfind('\n', 0, start) + 1:start]
assert not prefix.strip()
lines = json.dumps(seed, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0] + nl + nl.join(prefix + s for s in lines[1:])
newtext = text[:start] + replacement + text[start + length:]
assert json.loads(newtext) == obj
assert newtext[:start] == text[:start] and newtext[start + len(replacement):] == text[start + length:]
restored = copy.deepcopy(seed)
for k in ['state', 'last_checked', 'next', 'reading_records']:
    restored[k] = before_seed[k]
del restored[key]
old_entry = next(x for x in before_seed['entries'] if x['name'] == entry['name'])
new_entry = next(x for x in restored['entries'] if x['name'] == entry['name'])
for k in ['state', 'next']:
    new_entry[k] = old_entry[k]
assert restored == before_seed
prepared[rel] = newtext.encode()

# All preconditions and exact replacements are checked before writing any maintenance file.
for rel, data in prepared.items():
    (R / rel).write_bytes(data)
records = [{'before': record(D / 'before' / rel), 'after': record(R / rel),
            'changes': [{'before': a, 'after': b} for a, b in repairs.get(rel, [])]}
           for rel in prepared]
save(D / 'maintenance-check.json', {'passed': True, 'files': records,
     'README_replacements': 4, 'README_other_bytes_preserved': True,
     'inbox_bytes_outside_Seed_preserved': True, 'other_Seed_entries_and_previous_checkpoints_preserved': True,
     'handoff_remaining_old_bytes_preserved': True, 'implementation_log_append_only': True})
save(D / 'existing-work-map.json', {'parent_commit': BASE,
     'Seed_spatial_before_state': old_entry['state'], 'new_primary_report_readings': 3,
     'existing_Labs': [
         {'root': 'labs/154-star-surface', 'index_records': 2118, 'formal_page': 'docs/zh-cn/labs/star-surface.md',
          'acceptance': 'research/hunyuan-3d-formal-acceptance-v1.json', 'formal_local_acceptance_date': '2026-10-25',
          'existing_trained_quality_passed': False, 'full_training_executed': False},
         {'root': 'labs/155-doorway-world', 'index_records': 4263, 'formal_page': 'docs/zh-cn/labs/doorway-world.md',
          'acceptance': 'research/hunyuan-world-formal-acceptance-v1.json', 'formal_local_acceptance_date': '2026-10-25',
          'existing_M_dual_joint_success': {'passed': 0, 'worlds': 2}, 'DDP_BF16_runtime_implemented': False}],
     'preserved_non_README_index_records_expected': 6379, 'README_only_state_repairs': 4,
     'new_model_or_training_execution': False, 'new_incremental_design_complete': False})
print(json.dumps({'passed': True, 'maintenance_files': len(prepared), 'README_repairs': 4, 'only_Seed_inbox_object_changed': True}))
