"""Integrate two complete author candidates; retain their frozen source versions."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
freeze = ROOT / 'research/reading/rl-foundations-course-freeze.json'
freeze_sha = '1399eadde2781d8ac81ca53e90556dc4c2da7b24e9c730f7b78f7d61a64f93ce'
assert hashlib.sha256(freeze.read_bytes()).hexdigest() == freeze_sha
package = json.loads(freeze.read_bytes())
for item in package['products'] + package['dependencies']:
    raw = (ROOT/item['path']).read_bytes()
    assert len(raw) == item['bytes'] and hashlib.sha256(raw).hexdigest() == item['sha256'], item['path']
target_dir = ROOT / 'docs/zh-cn/course/11-reinforcement'
target_dir.mkdir(exist_ok=True)
names = ('learning-from-scores', 'policy-gradients-from-expectations')
edits = {
    'learning-from-scores': {
        '$a$ 是动作，$s$ 是当前可见的情况，竖线读作“在……条件下”。':
        '$a$ 是动作，$s$ 表示当前可见的情况，这里称为**状态**；竖线读作“在……条件下”。',
    },
    'policy-gradients-from-expectations': {
        '若EOS是结束动作，应在相应的轨迹概率与有效位置规则中说明它是否计入。':
        '若EOS是模型选出的结束动作，就应把这一步也计入轨迹概率；因固定长度上限而截断，则按另外的终止规则处理。',
        '如果直接把16个动作项平均，梯度会缩为1/2。固定两步时可以看成学习率尺度改变；回合长短不同时，还可能改变各回合的相对权重。不能只看到代码里有`.mean()`就认为目标相同。':
        '如果直接把16个动作项平均，梯度会缩为1/2。更一般地，同一批有B个回合、N个有效动作，整批动作一起平均，与每回合先求和再除B，只差B/N这个整体倍数，批内各回合的相对权重没变；不同批的B/N可能不同。另一种写法是先将每个回合除以它自己的长度，再对回合平均，这才会在回合长短不同时改变它们的相对权重。不能只看到代码里有`.mean()`就认为目标相同。',
    },
}
rows = []
for name in names:
    source = ROOT / f'research/reading/rl-foundations-drafts/{name}.md'
    content = source.read_text('utf-8')
    for before, after in edits[name].items():
        assert content.count(before) == 1, before
        content = content.replace(before, after)
    target = target_dir / (name+'.md')
    if target.exists():
        assert target.read_text('utf-8') == content, 'Refuse to replace revised formal chapter'
    else:
        with target.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(content)
    rows.append({'name': name, 'author_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                 'initial_formal_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'root_edits': edits[name]})
static = (ROOT/'research/check-merging.mjs').read_text('utf-8')
static = static.replace("['combining-adapted-models']", repr(list(names)))
static = static.replace('course/10-finetuning/', 'course/11-reinforcement/')
static = static.replace('Integrated model merging chapter:', 'Integrated RL foundation chapters:')
browser = (ROOT/'research/check-merging-browser.py').read_text('utf-8')
browser = browser.replace("('combining-adapted-models',)", repr(names))
browser = browser.replace('course/10-finetuning/', 'course/11-reinforcement/')
browser = browser.replace('default=4240', 'default=4242').replace('merging-browser-', 'rl-foundations-browser-')
for filename, content in [('check-rl-foundations.mjs', static), ('check-rl-foundations-browser.py', browser)]:
    target = ROOT/'research'/filename
    if target.exists():
        assert target.read_text('utf-8') == content, 'Refuse to replace revised checker'
    else:
        with target.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(content)
record = {'status': 'integrated_pending_independent_and_browser_review', 'author_freeze_sha256': freeze_sha,
          'author_backup_commit': '0511aa6b037b2646c3d763f56a4166950289d1bd',
          'verified_products': len(package['products']), 'verified_dependencies': len(package['dependencies']),
          'chapters': rows}
with (ROOT/'research/reading/rl-foundations-course-root-intake.json').open('x', encoding='utf-8', newline='\n') as handle:
    json.dump(record, handle, ensure_ascii=False, indent=2)
    handle.write('\n')
print(json.dumps(record, ensure_ascii=False))
