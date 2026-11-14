"""Check all reader scoring and length choices against the exact Python and model records."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, ROOT, LAB, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT / '.references/qwen-math-pages'
scratch.mkdir(exist_ok=True)
course = 'course/14-evaluation-reliability/scoring-text-and-code'
model, paper, lab = 'models/qwen-math', 'papers/qwen-math', 'labs/whole-boxes'
options = dict(pages=[model, paper, lab], terms=['谁负责解题','同一张表里的三种成绩','答案写完了吗'],
               widget='.box-experiment', clipping='.box-experiment,.box-options,.box-output,.box-totals',
               scratch=scratch.relative_to(ROOT).as_posix(), downloadLabel='下载装箱与平均数 CPU 实验包',
               linkPairs=[['course/11-reinforcement/test-time-compute',model],[course,paper],[course,lab],[model,lab],[paper,model],[lab,paper],['models/qwen3',model]])



def browser(code, name):
    process = subprocess.run(['node',cli,'-s=qmath189','run-code',code],cwd=ROOT,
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
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 7
assert len(web['bookmarks']) == len(web['searches']) == 3
save('browser.json',web)
states = browser((HERE/'controls.js').read_text('utf8'),'controls')
def load(name):
    return json.loads((LAB/name).read_bytes())

sys.path.insert(0,str(LAB))
from run import results

questions={q['id']:q for q in load('problems.json')}
records={b:{r['id']:r for r in load(name)['records']} for b,name in [('128','outputs-128.json'),('256','outputs.json')]}
grades={b:results(int(b)) for b in records}
seen=set()
for state in states:
    id,b,rule,text=(state[k] for k in ('id','budget','rule','text'))
    group=grades[b]
    row=next(r for r in group if r['id']==id)
    seen.add((id,b,rule))
    assert text['prompt']==questions[id]['text'] and text['output']==records[b][id]['output'].strip()
    assert text['value']==(row['box'] or '没有完整方框') and text['target']==row['target']
    verdict='未提取到答案' if row['box'] is None else '符合当前规则' if row[rule] else '与当前规则不符'
    stop='达到长度上限' if row['stop']=='limit' else '遇到结束标记'
    assert text['score']==f"{verdict}。已生成 {row['generated_tokens']} 个词元，{stop}。"
    short,long=records['128'][id]['output_ids'],records['256'][id]['output_ids']
    assert short==long[:len(short)]
    assert text['prefix']==f'两次输出从开头起共有 {len(short)} 个相同编号；短预算实际输出 {len(short)} 个，长预算 {len(long)} 个。'
    present=sum(r['box'] is not None for r in group)
    matches=sum(r[rule] for r in group)
    assert text['totals p']==f'提取到答案 {present} / 4，按当前规则命中 {matches} / 4；只看已提取的回答，命中 {matches} / {present}。'
assert len(states)==16 and seen=={(id,b,r) for id in questions for b in records for r in ('exact_numeric','literal_match')}
archive = scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/whole-boxes'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for path in web['screenshots']:
    shutil.copyfile(ROOT/path,shots/Path(path).name)
report=dict(layouts=24,links=7,self_checks=9,bookmarks=3,searches=3,states=len(states),
            generations=8,rules=2,matched_prefix_ids=sum(len(r['output_ids']) for r in records['128'].values()),
            screenshots=len(web['screenshots']),reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
save('acceptance.json',report)
print(report)
