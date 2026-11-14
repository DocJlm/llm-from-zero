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
SCRATCH = ROOT / '.references/granite42-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=g42pages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/granite-41-42','papers/granite-41-42','labs/reading-room-turns'],
               widget='.room-lab', clipping='.room-lab,.room-controls,.room-version,.room-outputs',
               scratch='.references/granite42-pages', downloadLabel='下载阅览室对话 CPU 实验包',
               firstCourse='course/10-finetuning/chat-templates-and-labels', secondCourse='course/11-reinforcement/reasoning-model-pipeline',
               labCourse='course/11-reinforcement/reasoning-model-pipeline',
               terms=['接着一条桌位记录作答','三种尺寸各走哪条路','阅览室对话实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
def identity(row):
    return (row['version'],row['stage'],row['mode'],row['keep_old'],row['generation_prefix'])
evidence = {identity(r):r for r in json.loads((HERE/'template-results.json').read_bytes())['rows']}
assert len(evidence)==48
for state in states:
    assert len(state['versions'])==2
    for version, shown in zip(('4.1','4.2'),state['versions']):
        ref = evidence.pop((version,state['stage'],state['mode'],state['keep'],state['prefix']))
        ids = shown['ids']
        assert shown['open'] and shown['title']==f'Granite {version} · 3B'
        assert shown['count']==f"{ref['token_count']} 个输入词元" and len(ids)==ref['token_count']
        assert sha256(shown['text'].encode()).hexdigest()==ref['text_sha256']
        assert sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()==ref['ids_sha256']
        assert shown['values']==[' '.join(map(str,ids[-6:])), '保留' if ref['old_marker'] else '未写入',
                                 '保留' if ref['new_marker'] else '未写入']
assert not evidence and len(states)==24
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/reading-room-turns'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=len(states), tokenizer_outputs=2*len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
