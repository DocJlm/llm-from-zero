"""Compare the production controls and actual browser download to the CPU reference."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, ROOT, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT/'.references/bge-pages'
scratch.mkdir(exist_ok=True)
family, paper, lab = 'models/bge','papers/bge-m3','labs/reading-room-retrieval'
course='course/15-applications/retrieval-vectors'
fusion='course/15-applications/fusion-and-reranking'
options=dict(pages=[family,paper,lab],terms=['先给告示建索引','三条检索路线','补办说明去哪了'],
             scratch='.references/bge-pages',downloadLabel='下载阅览室检索 CPU 实验包',
             widget='.reading-room',clipping='.reading-room,.rr-controls,.rr-scores,.rr-ranking',
             linkPairs=[[course,family],[fusion,lab],[fusion,paper],[family,lab],[lab,paper],[paper,family]])


def browser(code,label):
    run = subprocess.run(['node',cli,'-s=bge185','run-code',code],cwd=ROOT,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:2200])
    return json.JSONDecoder().raw_decode(log.split('### Result\n')[1].lstrip())[0]


protocol = (ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')','browser')
assert not web['errors'] and len(web['layouts'])==24 and len(web['links'])==6
assert len(web['bookmarks'])==len(web['searches'])==3
(HERE/'browser.json').write_bytes((json.dumps(web,ensure_ascii=False,indent=2)+'\n').encode())

from reader import LAB
sys.path.insert(0,str(LAB))
from run import rank
items=browser((HERE/'controls.js').read_text('utf8'),'controls')
cards=json.loads((LAB/'cards.json').read_bytes())
queries={q['id']:q for q in cards['queries']}
docs={d['id']:d['text'] for d in cards['documents']}
data=json.loads((LAB/'representations.json').read_bytes())
reference=json.loads((HERE/'rankings.json').read_bytes())
wanted={(r['query'],r['pool'],r['mode']) for r in reference}
rank_rows=0
for state in items['states']:
    q,p,m=state['q'],state['p'],state['m']
    wanted.remove((q,p,m))
    out=rank(q,m,p)
    target=out['target']
    order=[r['document'] for r in out['ranking']]
    pos='排在第 '+str(order.index(target)+1)+' 位' if target in order else '未入选'
    assert state['line']==f'{len(order)} 张入选。参考卡 {target} {pos}。'
    for (t,txt),r in zip(state['ranks'],out['ranking'],strict=True):
        assert t==f"{r['document']} · {r['score']:.4f}" and txt==docs[r['document']]
        rank_rows+=1
assert not wanted
pair_keys={(q,d) for q in queries for d in docs}
maxima=terms=0
for s in items['pairs']:
    q,d=s['q'],s['d']
    pair_keys.remove((q,d))
    a,b=data['texts'][q],data['texts'][d]
    pair=next(r for r in data['pairs'] if r['query']==q and r['document']==d)
    row=next(r for r in rank(q)['ranking'] if r['document']==d)
    assert s['doc']==docs[d] and s['query']==queries[q]['text']
    assert s['scores']==[f"{row[k]:.4f}" for k in ('dense','sparse','multi','score')]
    assert s['empty']==('' if row['shared'] else '没有共同的正权重词元，词面分为 0。')
    for text,(k,v) in zip(s['common'],row['shared'].items(),strict=True):
        token=a['tokens'][a['ids'].index(int(k))]
        assert text==f"{token} · {a['lexical'][k]:.4f} × {b['lexical'][k]:.4f} ≈ {v:.4f}"
        terms+=1
    for i,(text,j) in enumerate(zip(s['winners'],row['best_document_positions'],strict=True)):
        value=pair['interactions'][i][j-1]
        assert text==f"{a['tokens'][i+1]} → {b['tokens'][j]}（告示位置 {j}），{value:.4f}"
        maxima+=1
assert not pair_keys
archive=scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/reading-room-retrieval'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for f in web['screenshots']: shutil.copyfile(ROOT/f,shots/Path(f).name)
result=dict(layouts=24,links=6,self_checks=9,bookmarks=3,searches=3,states=len(items['states']),
            ranked_rows=rank_rows,pairs=len(items['pairs']),matching_terms=terms,token_maxima=maxima,
            screenshots=len(web['screenshots']),reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
(HERE/'acceptance.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result)
