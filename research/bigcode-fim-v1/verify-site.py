"""Compare each visible code hole, token span and execution outcome to the CPU records."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, ROOT, LAB, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT / '.references/bigcode-pages'
scratch.mkdir(exist_ok=True)
course = 'course/14-evaluation-reliability/scoring-text-and-code'
model, paper, lab = 'models/bigcode', 'papers/starcoder2', 'labs/code-hole'
options = dict(pages=[model, paper, lab], terms=['BigCode 家族','补对一行代码怎样计分','光标后面的变量叫什么'],
               widget='.hole-lab', clipping='.hole-lab,.hole-prompt,.hole-file,.hole-ids,.hole-output',
               scratch=scratch.relative_to(ROOT).as_posix(), downloadLabel='下载代码填空 CPU 实验包',
               linkPairs=[[course,model],[course,paper],[course,lab],[model,lab],[paper,model],[lab,paper],['course/05-text-language/tokenizers-and-bpe',lab]])



def browser(code, name):
    process = subprocess.run(['node',cli,'-s=big188','run-code',code],cwd=ROOT,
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
def load(filename):
    return json.loads((LAB/filename).read_bytes())

encodings={(r['case'],r['model'],r['delimiter']):r for r in load('encodings.json')}
assert len(states['encodings'])==8
for state in states['encodings']:
    r=encodings.pop((state['task'],state['model'],state['delimiter']))
    assert state['prompt']==r['text'] and state['ids']==' '.join(map(str,r['ids']))
    detail='三个标记各占一个编号。' if r['native'] else '三个标记都被拆开。'
    assert state['count']==f"整串 {len(r['ids'])} 个编号。"+detail
    assert state['names']==[m['text'] for m in r['markers']]
    assert state['markers']==[' '.join(map(str,m['ids'])) for m in r['markers']]
assert not encodings
cases={c['id']:c for c in load('cases.json')}
executions=load('executions.json')
assert {(r['task'],r['patch']) for r in states['handmade']}=={(c,p) for c in cases for p in cases}
for item in states['handmade']:
    case,patch=cases[item['task']],cases[item['patch']]
    assert item['file']==case['prefix']+patch['middle']+case['suffix']
    wanted=[r for r in executions if r['case']==case['id'] and r['patch']==patch['id']]
    assert item['results']==[f"输入 {r['input'][0]}、{r['input'][1]} → {r['display']}" for r in wanted]
samples={(r['case'],r['mode']):r for r in load('generated.json')['records']}
tests={(r['case'],r['mode']):r for r in load('generation-tests.json')}
for item in states['generations']:
    key=(item['task'],item['mode'])
    output,report=samples.pop(key),tests[key]
    assert item['line']==(output['output'] or '（空行）')
    syntax='语法通过' if report['syntax']=='ok' else '语法检查报 '+report['syntax']
    assert item['score']==f"{syntax}，通过 {report['passed']} / 3 个用例。"
    assert item['results']==[f"输入 {t['input'][0]}、{t['input'][1]} → {t['display']}（{'符合预期' if t['passed'] else '与预期不符'}）" for t in report['tests']]
assert not samples
archive = scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/code-hole'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for path in web['screenshots']:
    shutil.copyfile(ROOT/path,shots/Path(path).name)
report=dict(layouts=24,links=7,self_checks=9,bookmarks=3,searches=3,encodings=8,marker_spans=24,
            hand_written_runs=12,model_generations=6,model_tests_executed=sum(len(r['tests']) for r in tests.values()),
            screenshots=len(web['screenshots']),reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
save('acceptance.json',report)
print(report)
