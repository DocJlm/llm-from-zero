"""Validate saved research evidence; never infer reading from acquisition alone."""
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / 'research/reading'
ledger_paths = [READING / 'claude-constitutional-reading.jsonl',
                READING / 'claude-constitutional-reading-completion.jsonl']
records = [json.loads(line) for path in ledger_paths
           for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
paper_records = [r for r in records if r.get('pages')]
coverage = Counter(p for r in paper_records for p in r['pages'])
assert sorted(coverage) == list(range(1, 35))
assert all(count == 1 for count in coverage.values())

verification = []
for label in ('v1', 'research-introduction', 'constitution-blog', 'system-cards-index'):
    path = ROOT / 'research/manifests' / ('claude-constitutional-' + label + '.json')
    record = json.loads(path.read_text(encoding='utf-8'))
    payload = (ROOT / record['cache_path']).read_bytes()
    actual = hashlib.sha256(payload).hexdigest()
    assert actual == record['sha256'] and len(payload) == record['bytes']
    verification.append({'source': record['source_url'], 'sha256': actual, 'bytes': len(payload), 'match': True})
    record['state'] = 'entry_inventory_only' if label == 'system-cards-index' else 'full_text_read'
    record['reading_records'] = [p.relative_to(ROOT).as_posix() for p in ledger_paths]
    record['reading_checked_at'] = '2026-09-19'
    record['scope'] = {
        'v1': 'All 34 text pages and page images, Figures 1-12, all appendices and sample tables; cited works not implicitly read.',
        'research-introduction': 'Full official introduction body; largely duplicate of paper abstract; linked memo and related articles unread.',
        'constitution-blog': 'Full body, all principle groups and both endnotes; both original images visually inspected in browser; linked January 2026 constitution unread.',
        'system-cards-index': '19 index names, months and source links only; all downstream system cards remain entry_only_unread.',
    }[label]
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

cache = ROOT / '.references/anthropic/claude-constitutional-system-cards-index'
lines = (cache / 'text.txt').read_text(encoding='utf-8').splitlines()
links = json.loads((cache / 'links.json').read_text(encoding='utf-8'))
starts = [i for i, s in enumerate(lines) if s == 'Read system card']
assert len(starts) == len(links) == 19
inventory = []
for i, (position, link) in enumerate(zip(starts, links), 1):
    name, date = lines[position-2], lines[position-1]
    inventory.append({
        'index_position': i, 'name': name, 'date_as_index': date,
        'url_as_index': link['url'], 'status': 'entry_only_unread',
        'index_visible_difference': 'combined-model entry' if ' and ' in name else 'single named entry',
        'architecture_parameters_training_evaluation': 'not established by index',
    })
inv = {
    'source': 'https://www.anthropic.com/system-cards',
    'snapshot_sha256': '9b22d10a031bd7eae9696169c8d78f5730f6f89726bbd26caee3bdf5a07d5249',
    'checked_at': '2026-09-19',
    'newest_month_observed': 'September 2026',
    'newest_dated_entry_observed': 'Claude Fable 5.1 and Mythos 5.1',
    'scope': 'Index only. No downstream card has been read in this research batch. The index is not a complete model release history or API availability statement.',
    'entries': inventory,
}
(READING / 'claude-constitutional-version-inventory.json').write_text(json.dumps(inv, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
table = '\n'.join(f"| {r['index_position']} | [{r['name']}]({r['url_as_index']}) | {r['date_as_index']} | 待读 |" for r in inventory)
summary = '''# Claude 官方 system cards 入口盘点

快照日期 2026-09-19。仅依据 [官方索引](https://www.anthropic.com/system-cards) 的名称、月份和链接，不从记忆补型号；所有下游卡片均未读。

最新标注月份为 September 2026，对应 Claude Fable 5.1 and Mythos 5.1。该观察说明索引收录状态，不说明确切发布日期、API 可用性或已验证能力。索引标题与 URL 按原样保留。

| 索引位置 | 名称与原始入口 | 索引日期 | 卡片正文 |
|---|---|---|---|
'''+table+'''

可以确认的差异只有：月份、型号名称、单型号或合并卡片，以及 Sonnet 3.5 有早期项和标 new 的后期合并项。架构、参数量、训练方法、上下文、评测和部署约束等技术差异均待卡片正文核对。页面不是严格时间顺序，且缺失的历史型号不能据此断定不存在。Sonnet 4.6 的源链接为 http，本包原样记录，未验证其跳转终点。

2022 CAI 研究论文、2023 constitution 博客与这些产品卡片承担不同证据角色。论文可支持早期方法带读，不能单凭它推断上述型号沿用完全相同训练流程。
'''
(READING / 'claude-constitutional-version-inventory.md').write_text(summary, encoding='utf-8')

spec = importlib.util.spec_from_file_location('cai_arithmetic', READING / 'claude-constitutional-arithmetic.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
(READING / 'claude-constitutional-arithmetic-result.json').write_text(json.dumps(module.result(), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
validation = {
    'checked_at': '2026-09-19', 'paper_pages_recorded': len(coverage),
    'paper_records': len(paper_records), 'no_overlap_or_missing_page': True,
    'ledger_records': len(records), 'index_entries_unread': len(inventory),
    'source_integrity': verification,
    'reading_scope_warning': 'File integrity and ledger coverage checks validate saved evidence, not independently prove reading. Actual reading scope is documented per record.',
}
(READING / 'claude-constitutional-validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(validation, ensure_ascii=False, indent=2))
