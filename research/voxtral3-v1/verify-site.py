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
SCRATCH = ROOT / '.references/voxtral3-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=vox3pages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/voxtral-3','papers/voxtral-3','labs/speaker-assignment'],
               widget='.speaker-lab', clipping='.speaker-lab,.speaker-result,.costs,.turns',
               scratch='.references/voxtral3-pages', downloadLabel='下载包裹交接 CPU 实验包',
               firstCourse='course/16-multimodal/speech-generation-dialogue', secondCourse='course/16-multimodal/speech-recognition',
               labCourse='course/16-multimodal/speech-recognition',
               terms=['Voxtral 3 怎样接住一句插话','术语找全了还会错在哪','包裹交接实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
from itertools import permutations
ref = {r['case']:r for r in json.loads((LAB/'reference.json').read_bytes())}
wanted = {(key,i) for key,r in ref.items() for i,_ in enumerate(permutations(r['candidate_labels']))}
for row in states:
    name, i = row['name'], row['i']
    wanted.remove((name,i))
    r = ref[name]
    label = lambda v: '空' if v is None else v
    perm = list(permutations(range(len(r['candidate_labels']))))[i]
    assert row['referenceTurns']==[' · '.join(t) for t in ref['exact']['turns']]
    assert row['turns']==[' · '.join(t) for t in r['turns']]
    assert row['columns']==list(map(label,r['candidate_labels'])) and row['labels']==list(map(label,r['reference_labels']))
    assert row['matrix']==r['cost_matrix'] and row['chosen']==[[j] for j in perm]
    assert row['pairText']=='，'.join(label(r['reference_labels'][a])+'→'+label(r['candidate_labels'][b]) for a,b in enumerate(perm))
    cost=sum(r['cost_matrix'][a][b] for a,b in enumerate(perm))
    assert row['totals']==[
        f"当前配对共 {cost} 次编辑；最少 {r['speaker_errors']} 次，有 {r['tied_best']} 套配对达到最少。",
        f"普通词错率 {r['plain_errors']} / 8，分人词错率 {r['speaker_errors']} / 8。",
        f"找回目标词 {len(r['target_types_recalled'])} / 2：{'、'.join(r['target_types_recalled'])}。出现的干扰词：{'、'.join(r['distractor_types_present']) or '无'}。"]
assert not wanted and len(states)==20
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/speaker-assignment'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
