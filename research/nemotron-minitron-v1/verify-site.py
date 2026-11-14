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
SCRATCH = ROOT / '.references/minitron-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=mini178', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/minitron','papers/minitron','labs/label-channel-pruning'],
               widget='.prune-lab', clipping='.prune-lab,.prune-inputs,.prune-prob,.prune-loss',
               scratch='.references/minitron-pages', downloadLabel='下载标签通道 CPU 实验包',
               firstCourse='course/09-modern-architectures/shared-key-values', secondCourse='course/10-finetuning/learning-from-a-teacher',
               labCourse='course/10-finetuning/learning-from-a-teacher',
               terms=['缩小了模型的哪些尺寸','剪完以后还要比什么','标签通道实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
import importlib.util
spec = importlib.util.spec_from_file_location('label_pruning_cpu', LAB/'run.py')
cpu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cpu)
data = json.loads((LAB/'labels.json').read_bytes())
evidence = cpu.experiment(data)
assert evidence == json.loads((HERE/'lab-results.json').read_bytes())
targets = [cpu.probabilities(cpu.project(data['down'],cpu.hidden(data['up'],x))) for x in data['recovery']]
keys = {tuple(r['keep']):r for r in evidence['candidates']}
choices = ['auto', *('/'.join(map(str,k)) for k in keys)]
remaining = {(mode,choice,step) for mode in evidence['calibration'] for choice in choices for step in (False,True)}
fmt = lambda values: '，'.join(f'{v:.6f}' for v in values)
for state in states:
    mode,choice,step = state['mode'],state['choice'],state['recovered']
    remaining.remove((mode,choice,step))
    policy = evidence['calibration'][mode]
    keep = policy['keep'] if choice=='auto' else list(map(int,choice.split('/')))
    join_ids = lambda xs: '、'.join(map(str,xs))
    assert state['selection']==f"校准建议 {join_ids(policy['keep'])}，当前保留 {join_ids(keep)}。"
    assert state['open'] and state['means']=='通道 0 至 3 的平均激活依次为 '+fmt(policy['mean_activation'])+'。'
    up = [data['up'][j] for j in keep]
    down = [[row[j] for j in keep] for row in data['down']]
    if step:
        down = cpu.fit_step(up,down,data['recovery'],targets,data['learning_rate'])
    assert state['up']==list(map(fmt,up)) and state['down']==list(map(fmt,down))
    score = keys[tuple(keep)]
    suffix = 'after' if step else 'before'
    loss = [f"{score[name+'_kl_'+suffix]:.6f}" for name in ('recovery','validation')]
    assert len(state['samples'])==len(data['validation'])==5
    for x,sample in zip(data['validation'],state['samples']):
        assert sample['losses']==loss
        assert sample['input']=='横、纵、明暗依次为 '+'，'.join(format(v,'g') for v in x)+'。'
        p = cpu.probabilities(cpu.project(data['down'],cpu.hidden(data['up'],x)))
        q = cpu.probabilities(cpu.project(down,cpu.hidden(up,x)))
        expected = [[name,f'{a:.6f}',f'{b:.6f}'] for name,a,b in zip(data['output_labels'],p,q)]
        assert sample['probabilities']==expected
assert not remaining and len(states)==28
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/label-channel-pruning'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=5*len(states), distribution_pairs=5*len(states), probability_rows=15*len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
