"""Compare rendered PairRM decisions, swap behavior and every ranking to the CPU records."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, ROOT, LAB, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT / '.references/pairrm-pages'
scratch.mkdir(exist_ok=True)
course = 'course/10-finetuning/preferences-and-reward-models'
model, paper, lab = 'models/pairrm', 'papers/llm-blender', 'labs/answer-order'
options = dict(pages=[model, paper, lab], terms=['PairRM 怎样比较两份回答','五份回答怎样选出第一名','交换回答的位置'],
               widget='.answer-pair', clipping='.answer-pair,.pair-answers,.pair-verdict,.pair-ranking',
               scratch=scratch.relative_to(ROOT).as_posix(), downloadLabel='下载回答顺序 CPU 实验包',
               linkPairs=[[course,model],[course,paper],[course,lab],[model,lab],[paper,model],[lab,paper]])
sys.path.insert(0, str(LAB))
from run import compare


def browser(code, name):
    process = subprocess.run(['node',cli,'-s=pair187','run-code',code],cwd=ROOT,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    content = process.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(name+'.log')).write_bytes(content.encode())
    if process.returncode or '### Result\n' not in content or '### Error' in content:
        raise RuntimeError(content[:2500])
    return json.JSONDecoder().raw_decode(content.split('### Result\n')[1].lstrip())[0]


def save(name, value):
    (HERE/name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())


protocol = (ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')','browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['bookmarks']) == len(web['searches']) == 3
save('browser.json',web)
states = browser((HERE/'controls.js').read_text('utf8'),'controls')
rows = {(r['prompt'],r['left'],r['right']):r for r in json.loads((LAB/'comparisons.json').read_bytes())}
cases = {r['id']:r for r in json.loads((LAB/'prompts.json').read_bytes())}
scalar = {(r['prompt'],r['answer']):r['score'] for r in json.loads((LAB/'scalar.json').read_bytes())['rows']}
seen = set()
for item in states['records']:
    q, a, b, data = (item[k] for k in ('prompt','left','right','data'))
    row, rev = rows[q,a,b], rows[q,b,a]
    seen.add((q,a,b))
    assert data['instruction'] == cases[q]['instruction']
    assert [data['left-answer'],data['right-answer']] == [cases[q]['answers'][i] for i in (a,b)]
    assert data['reference'].endswith(cases[q]['reference'])
    margin = row['margin']
    direction = '同一回答放在两边。这个差值只用来检查位置影响。' if a==b else (
        f'这次模型偏向左边的 {a}。' if margin>0 else f'这次模型偏向右边的 {b}。' if margin<0 else '本次两个回答同分。')
    assert data['pair-verdict'] == f'左分减右分 {margin:.3f}'+direction
    markers = '、'.join(map(str,row['markers']))
    assert data['pair-heads'] == f"左 {row['left_head']:.3f}，右 {row['right_head']:.3f}。提示、左、右三个标记的位置依次为 {markers}（从 0 数）。"
    assert data['pair-reverse'] == f"反过来放的原始分差为 {rev['margin']:.3f}。统一从当前左侧回答看，两次的平均优势为 {(margin-rev['margin'])/2:.3f}。"
    assert data['swapped'] == [b,a] and data['swapDisabled'] == (a==b)
    x,y=scalar[q,a],scalar[q,b]
    assert data['scalar-scores'] == f'OpenAssistant 单独给 {a} 打 {x:.3f} 分，给 {b} 打 {y:.3f} 分。左减右为 {x-y:.3f}。'
    assert data['swappedScore'] == f"左分减右分 {rev['margin']:.3f}"
assert seen == set(rows) and len(states['records']) == 32
assert {(r['prompt'],r['rule']) for r in states['ranks']} == {(q,k) for q in cases for k in ('net','wins')}
for r in states['ranks']:
    view = compare(r['prompt'])
    key = 'max_logits' if r['rule']=='net' else 'max_wins'
    expected = []
    for id in view['order'][key]:
        value = view['totals'][id][key]
        expected.append(f'{id} · {value:.3f}' if r['rule']=='net' else f'{id} · {value} 胜')
    assert r['result']==expected
archive = scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/answer-order'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for path in web['screenshots']:
    shutil.copyfile(ROOT/path,shots/Path(path).name)
report=dict(layouts=24,links=6,self_checks=9,bookmarks=3,searches=3,ordered_comparisons=len(seen),
            keyboard_swaps=24,self_pairs=8,rankings=len(states['ranks']),screenshots=len(web['screenshots']),
            reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
save('acceptance.json',report)
print(report)
