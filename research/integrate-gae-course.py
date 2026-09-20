"""Copy the reviewed author chapter without rewriting its frozen original."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'research/reading/gae-course-1103.md'
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == '12099757734b99486409d21e7350ea56e9232a92e97ad587fa3dab4b3e0df42b'
content = raw.decode('utf-8').replace('\r\n', '\n')
before = '只改计算图就会改变更新方向，即使前向算出来的系数完全相同。'
after = '只改计算图就会改变梯度，即使前向算出来的系数完全相同；在这个单参数例子里，两种梯度的符号相同，大小不同。'
assert content.count(before) == 1
content = content.replace(before, after)
target = ROOT / 'docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md'
with target.open('x', encoding='utf-8', newline='\n') as handle:
    handle.write(content)

static = (ROOT / 'research/check-rl-foundations.mjs').read_text('utf-8')
static = static.replace("['learning-from-scores', 'policy-gradients-from-expectations']", "['baselines-values-advantages']")
static = static.replace('Integrated RL foundation chapters:', 'Integrated advantage-estimation chapter:')
browser = (ROOT / 'research/check-rl-foundations-browser.py').read_text('utf-8')
browser = browser.replace("('learning-from-scores', 'policy-gradients-from-expectations')", "('baselines-values-advantages',)")
browser = browser.replace('default=4242', 'default=4245').replace('rl-foundations-browser-', 'gae-integrated-browser-')
for name, text in [('check-gae-integrated.mjs', static), ('check-gae-integrated-browser.py', browser)]:
    with (ROOT / 'research' / name).open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)

record = {
    'status': 'integrated_pending_independent_and_browser_review',
    'author_backup_commit': 'ba8701419612d204dcbbbddf3cd922100625dab4',
    'author_sha256': hashlib.sha256(raw).hexdigest(),
    'initial_formal_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'root_edit': {'before': before, 'after': after},
    'scope': 'Root read the full candidate, six answers and six Lab59 Python files plus fixture/README. Integration is not final acceptance.'
}
with (ROOT / 'research/reading/gae-integrated-intake.json').open('x', encoding='utf-8', newline='\n') as handle:
    json.dump(record, handle, ensure_ascii=False, indent=2)
    handle.write('\n')
print(json.dumps(record, ensure_ascii=False))
