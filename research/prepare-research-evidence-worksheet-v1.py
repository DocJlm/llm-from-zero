"""Create an unfilled worksheet from the authored task; do not pre-credit reading."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/116-evidence-reading'
task = json.loads((LAB / 'reading-task-v1.json').read_text(encoding='utf-8'))
sources = {s['id']: s for s in task['sources']}
lines = ['# Lab116：我的证据阅读记录', '', '把这个模板复制到自己的新文件。下面的位置只用于导航，不代表你已经读过；实际范围由你填写。七句待核陈述均由本书为练习改写，不是原作者逐字引文。先独立记录，再看参考判断。', '']
for claim in task['claims']:
    lines += [f"## {claim['id']} 待核陈述", '', claim['statement'], '', '位置提示：', '']
    for hint in claim['source_hints']:
        source = sources[hint['id']]
        lines += [f"- [{source['title']}]({source['url']})，{source['version']}，{hint['location']}。"]
    lines += ['', f"阅读时追问：{claim['question']}", '', '- 我实际采用的来源与版本：待填写', '- 我实际读到的位置和范围：未读，待填写', '- 原文观察（与下面的推断分开）：待填写', '- 我的计算或推断及额外假设：待填写', '- 我的判断与理由：尚未判断', '- 仍未知的部分：待填写', '- 改写后的结论：待填写', '']
lines += ['## 算术附件', '', '完成真实运行后填写输出路径、输入摘要与自己的解释；不填模型成绩。', '', '- 本次报告位置：未运行', '- 输入SHA-256：待真实运行后填写', '- 哪些数来自作者报告，哪些例子由本书构造：待填写', '- 算术报告没有解决哪些阅读问题：待填写', '', '## 缺失证据与下一步', '', '| 尚缺什么 | 已查过的范围 | 为什么它影响结论 | 下一步怎样核查 |', '| --- | --- | --- | --- |', '| 待填写 | 待填写 | 待填写 | 待填写 |', '']
target = LAB / 'my-reading-template.md'
assert not target.exists()
target.write_text('\n'.join(lines), encoding='utf-8')
print(json.dumps({'path': target.relative_to(ROOT).as_posix(), 'claims': len(task['claims']), 'precredited_reading': False}, ensure_ascii=False))
