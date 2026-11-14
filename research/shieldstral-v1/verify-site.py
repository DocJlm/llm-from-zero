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
SCRATCH = ROOT / '.references/shieldstral-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=shieldpages', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/shieldstral','papers/shieldstral','labs/gallery-labels'],
               widget='.gallery-lab', clipping='.gallery-lab,.gallery-controls,.gallery-results,.gallery-cards',
               scratch='.references/shieldstral-pages', downloadLabel='下载展签判定 CPU 实验包',
               firstCourse='course/14-evaluation-reliability/evaluating-refusal-and-instruction-boundaries', secondCourse='course/14-evaluation-reliability/calibrating-confidence',
               labCourse='course/14-evaluation-reliability/calibrating-confidence',
               terms=['在回答哪一个是非题','遇到新问法怎样计分','展签判定实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
sys.path.insert(0, str(LAB))
from run import evaluate, cards, QUESTIONS
from itertools import product
corpus = cards()
wanted = set(product(QUESTIONS, (.25,.5,.75,.95), (False,True)))
outcomes = dict(tp='命中', fp='误报', fn='漏报', tn='正确排除')
def yesno(b):
    return '是' if b else '否'
def fraction(a,b):
    return f'{a} / {b} ≈ {a/b:.3f}' if b else f'{a} / 0（未定义）'
for state in states:
    q,t,e = (state[k] for k in ('question','threshold','equal'))
    wanted.remove((q,t,e))
    ref = evaluate(corpus,q,t,e)
    assert state['questionText']==ref['question'] and len(state['cards'])==6
    for card,row,lines in zip(corpus,ref['rows'],state['cards']):
        yes,no = card['logits'][q]
        assert lines==[f"{card['id']} · {card['text']}",
                       f"是 / 否原始分：{yes} / {no}，归一得分 {row['score']:.3f}",
                       f"人工标签{yesno(row['actual'])}，预测{yesno(row['predicted'])} · {outcomes[row['outcome']]}"]
    tp,fp,fn,tn = (ref['counts'][k] for k in ('tp','fp','fn','tn'))
    assert state['summary']==[f'命中 {tp}，误报 {fp}，漏报 {fn}，正确排除 {tn}。',
                              '精确率 '+fraction(tp,tp+fp),'召回率 '+fraction(tp,tp+fn),
                              'F1 '+fraction(2*tp,2*tp+fp+fn)]
assert not wanted and len(states)==16
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/gallery-labels'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=len(states), decisions=6*len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
