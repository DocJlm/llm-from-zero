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
SCRATCH = ROOT / '.references/nemotron-h-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=nh179', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/nemotron-h','papers/nemotron-h','labs/strip-block-search'],
               widget='.strip-lab', clipping='.strip-lab,.strip-options,.strip-winners,.strip-metrics',
               scratch='.references/nemotron-h-pages', downloadLabel='下载纸带工序 CPU 实验包',
               firstCourse='course/09-modern-architectures/selective-state-spaces', secondCourse='course/09-modern-architectures/architecture-budgets',
               labCourse='course/09-modern-architectures/architecture-budgets',
               terms=['把历史留在哪些层','候选为什么会换名次','纸带工序实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
import importlib.util
spec = importlib.util.spec_from_file_location('strip_search_cpu', LAB/'run.py')
cpu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cpu)
data = json.loads((LAB/'strips.json').read_bytes())
scenarios = {(r['length'],r['capacity']):r for r in json.loads((HERE/'strip-scenarios.json').read_bytes())}
names = {'state':'递推','point':'逐点','history':'存历史'}
for state in states:
    n,cap = state['n'],state['cap']
    evidence = cpu.experiment(data,cap,n)
    scenario = scenarios.pop((n,cap))
    assert state['count']==f"15 个候选中，{scenario['feasible']} 个符合预算。"
    assert scenario['winners']==evidence['winners']
    ids = lambda row: '、'.join(map(str,row)) if row else '无可行候选'
    assert state['winners']==[ids(evidence['winners'][k]) for k in ('proxy','joint_calibration_mse')]
    choices = {''.join(map(str,r['keep'])):r for r in evidence['rows']}
    for shown in state['rows']:
        row = choices.pop(shown['key'])
        assert shown['open'] and shown['cost']==f"共用 {row['slots']} 个历史数，"+('符合预算。' if row['feasible'] else '超过预算。')
        assert shown['metrics']==[f'{row[k]:.6f}' for k in ('proxy','joint_calibration_mse','validation_mse')]
        costs = {'state':1,'point':0,'history':2*n}
        blocks = data['blocks']
        assert shown['slots']==[f"第 {i} 道（{names[blocks[i][0]]}）保留 {costs[blocks[i][0]]} 个数" for i in row['keep']]
        assert shown['singles']==[f"只删第 {i} 道时，校准均方差为 {evidence['single_block_mse'][i]:.6f}" for i in range(len(blocks)) if i not in row['keep']]
    assert not choices and len(state['rows'])==15
assert not scenarios and len(states)==24
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/strip-block-search'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=15*len(states), deployment_scenarios=len(states), error_values=45*len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
