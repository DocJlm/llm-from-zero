"""Check production navigation, activities and the reader download against the CPU evidence."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from reader import HERE, LAB, PUBLIC, ROOT, verify

CLI = sys.argv[1]
DIST = Path(sys.argv[2])
SCRATCH = ROOT / '.references/granite-early-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=gepages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/granite-early','papers/granite-early','labs/label-mixture'],
               widget='.mixture-lab', clipping='.mixture-lab,.mixture-controls,.mixture-loss,.mixture-input',
               scratch='.references/granite-early-pages', downloadLabel='下载印章配比 CPU 实验包',
               firstCourse='course/08-data-pretraining/continued-pretraining', secondCourse='course/08-data-pretraining/data-mixtures',
               labCourse='course/08-data-pretraining/data-mixtures',
               terms=['从哪个检查点继续训练','怎样给训练配比打分','印章配比实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
data = json.loads((HERE/'mixture-results.json').read_bytes())
domains = json.loads((LAB/'counts.json').read_bytes())['domains']
sides = ['正面', '背面']
key_of = lambda values: '/'.join(map(str, values))
rows = {key_of(row['quarters']): row for row in data['rows']}
count_lines = []
for domain in domains:
    size = sum(sum(ns) for ns in domain['validation'].values())
    lines = [f"{domain['name']} · {size} 个验证印章"]
    for side in sides:
        lines.append(f"{side}（圆／方／三角）：训练 {key_of(domain['train'][side])}，验证 {key_of(domain['validation'][side])}。")
    count_lines.append(lines)
metrics = ['macro', 'worst', 'micro']
orders = {metric: sorted(rows, key=lambda k: rows[k][metric]) for metric in metrics}
remaining = {(metric, key) for metric in metrics for key in rows}
for state in states:
    key, metric = state['key'], state['metric']
    remaining.remove((metric, key))
    row, order = rows[key], orders[metric]
    expected_rank = f"当前配比得分 {row[metric]:.6f}，排第 {order.index(key)+1} / 15。最低分配比为 {order[0]}。"
    assert state['rank'] == expected_rank, (state, expected_rank)
    assert state['open'] == [True, True] and state['counts'] == count_lines
    assert state['probabilities'] == [s+'：'+'，'.join(f'{v:.6f}' for v in row['probabilities'][s]) for s in sides]
    for i, cells in enumerate(state['table']):
        values = [row['domain_nll'][i], data['reference_nll'][i], row['relative_nll'][i]]
        assert cells == [domains[i]['name'], *(f'{v:.6f}' for v in values)], (key, metric, cells)
    assert len(state['table']) == len(domains) == 3
assert not remaining and len(states) == 45
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/label-mixture'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=len(states), candidate_metric_pairs=len(states), loss_rows=3*len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
