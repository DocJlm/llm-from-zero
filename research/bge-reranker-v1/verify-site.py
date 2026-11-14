"""Compare the production controls and actual browser download to the CPU reference."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, ROOT, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT/'.references/reranker-pages'
scratch.mkdir(exist_ok=True)
family,lab='models/bge','labs/notice-reranking'
fusion='course/15-applications/fusion-and-reranking'
options=dict(pages=[family,lab],terms=['先给告示建索引','领取地点被截掉了吗'],
             scratch='.references/reranker-pages',downloadLabel='下载失物公告 CPU 实验包',
             widget='.notice-lab',clipping='.notice-lab,.notice-controls,.notice-compare,.notice-ranking',
             linkPairs=[[fusion,lab],[family,lab],[lab,family],[lab,fusion]])
def browser(code,label):
    run = subprocess.run(['node',cli,'-s=bge186','run-code',code],cwd=ROOT,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:2200])
    return json.JSONDecoder().raw_decode(log.split('### Result\n')[1].lstrip())[0]


protocol = (ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')','browser')
assert not web['errors'] and len(web['layouts'])==16 and len(web['links'])==4
assert len(web['bookmarks'])==len(web['searches'])==2
(HERE/'browser.json').write_bytes((json.dumps(web,ensure_ascii=False,indent=2)+'\n').encode())

from reader import LAB
sys.path.insert(0,str(LAB))
from run import rank
states=browser((HERE/'controls.js').read_text('utf8'),'controls')
cards=json.loads((LAB/'notices.json').read_bytes())
wanted={(model,q,layout,cap,d) for model in ('base','v2-m3') for q in ('Q1','Q2') for layout in ('front','tail') for cap in (48,256) for d in 'ABCD'}
token_count=0
for state in states:
    model,q,layout,cap,d=(state[k] for k in ('model','q','layout','cap','d'))
    wanted.remove((model,q,layout,cap,d))
    report=rank(model,q,layout,cap)
    rows=report['ranked']
    row=next(r for r in rows if r['notice']==d)
    assert state['ranks']==[f"公告 {r['notice']} · {r['logit']:.4f}" for r in rows]
    ties='、'.join(r['notice'] for r in rows if r['logit']==rows[0]['logit'])
    full=cards['common']*cards['copies']+row['decision'] if layout=='tail' else row['decision']+cards['common']*cards['copies']
    assert state['texts']==[f"原始分最高的公告：{ties}。参考答案在 {report['target']}。",full,row['visible'],
        f"整对输入保留 {row['tokens']} / {row['full_tokens']} 个词元，独有说明保留 {row['decision_chars']} / {len(row['decision'])} 个字符。",
        "输入编号与本条完全相同："+'、'.join(row['same_input'])+"。",
        f"原始分 {row['logit']:.4f}，sigmoid 后 {row['sigmoid']:.4f}。",' '.join(map(str,row['ids']))]
    token_count+=row['tokens']
assert not wanted
archive=scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/notice-reranking'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for f in web['screenshots']: shutil.copyfile(ROOT/f,shots/Path(f).name)
result=dict(layouts=16,links=4,self_checks=6,bookmarks=2,searches=2,rankings=16,
            inspected_notices=len(states),token_ids=token_count,screenshots=len(web['screenshots']),
            reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
(HERE/'acceptance.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result)
