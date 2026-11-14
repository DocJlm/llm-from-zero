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
SCRATCH = ROOT / '.references/granite4-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=g4pages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/granite-4','papers/granite-4','labs/hybrid-history'],
               widget='.history-lab', clipping='.history-lab,.history-controls,.history-row,.history-track',
               scratch='.references/granite4-pages', downloadLabel='下载混合历史缓存 CPU 实验包',
               firstCourse='course/09-modern-architectures/selective-state-spaces', secondCourse='course/13-inference-deployment/kv-cache',
               labCourse='course/13-inference-deployment/kv-cache',
               terms=['怎样保存一段对话','图里的内存算了什么','混合缓存实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
sys.path.insert(0, str(LAB))
from run import ledger, profiles
from itertools import product
cfg = profiles()
wanted = set(product((0,1,7,8,512,528,529,530,4096,65536,131072),(1,2,8),(2,4)))
measured = {}
for name, options in json.loads((HERE/'cache-results.json').read_bytes())['results'].items():
    for option in options:
        w = {'torch.float16':2,'torch.float32':4}[option['dtype']]
        for cp in option['checkpoints']:
            measured[(name,cp['tokens'],option['batch'],w)] = {k:v for k,v in cp.items() if k!='tokens'}
observed = set()
for row in states:
    t,b,w = (row[k] for k in ('length','batch','width'))
    wanted.remove((t,b,w))
    gold = {name:ledger(p,t,b,w) for name,p in cfg.items()}
    maximum = max(r['total_bytes'] for r in gold.values())
    delta = gold['h-micro']['total_bytes']-gold['micro']['total_bytes']
    expected = '两种 Micro 的历史载荷相等。' if delta==0 else 'H-Micro 比 Micro '+('多' if delta>0 else '少')+f'用 {abs(delta):,} 字节。'
    assert row['gap']==expected and len(row['models'])==4
    for model in row['models']:
        name = model['name'].lower()
        ref = gold[name]
        assert model['labels']==['键值','卷积状态','循环状态','合计']
        assert model['values']==[f'{v:,} 字节' for v in ref.values()]
        assert len(model['bars'])==3 and all(abs(percent-100*ref[k]/maximum)<0.0001 for percent,k in zip(model['bars'],('kv_bytes','conv_bytes','ssm_bytes')))
        key = (name,t,b,w)
        if key in measured:
            assert measured[key]==ref
            observed.add(key)
assert not wanted and len(states)==66 and observed==set(measured) and len(observed)==32
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/hybrid-history'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=len(states), model_rows=4*len(states), cpu_tensor_checkpoints=len(observed),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
