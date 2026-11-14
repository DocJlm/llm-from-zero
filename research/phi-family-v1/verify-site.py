"""Exercise the three production pages and compare every browser card with the packaged CPU experiment."""
from fractions import Fraction as F
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, ROOT, PUBLIC, LAB, verify

cli,dist=sys.argv[1],Path(sys.argv[2])
scratch=ROOT/'.references/phi-pages'
scratch.mkdir(exist_ok=True)
family,paper,lab='models/microsoft-phi','papers/phi-textbooks','labs/catalog-neighbors'
course='course/08-data-pretraining/data-cleaning-dedup'
exam='course/14-evaluation-reliability/test-contamination'
opts=dict(pages=[family,paper,lab],widget='.neighbors-lab',clipping='.neighbors-lab,.neighbor-picks,.neighbor-scores,.neighbor-answers',
          scratch='.references/phi-pages',downloadLabel='下载书架近邻 CPU 实验包',
          terms=['小模型换了哪些课本','删题以后谁得了分','书架近邻实验'],
          linkPairs=[[course,family],[exam,paper],[exam,lab],[family,lab],[paper,family],[lab,paper]])


def browser(code,label):
    r=subprocess.run(['node',cli,'-s=phi182','run-code',code],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=r.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(label+'.log')).write_bytes(log.encode())
    if r.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:1800])
    result,_=json.JSONDecoder().raw_decode(log.split('### Result\n')[1].lstrip())
    return result


protocol=(ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web=browser('async page => ('+protocol+')(page,'+json.dumps(opts)+')','browser')
assert not web['errors'] and len(web['layouts'])==24 and len(web['links'])==6 and web['download']==PUBLIC.name
assert len(web['bookmarks'])==len(web['searches'])==3
(HERE/'browser.json').write_bytes((json.dumps(web,ensure_ascii=False,indent=2)+'\n').encode())
states=browser((HERE/'controls.js').read_text('utf8'),'controls')
data=json.loads((LAB/'cards.json').read_bytes())
expected=json.loads((HERE/'catalog-neighbors.json').read_bytes())
lookup={r['threshold']:json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8','run.py','--threshold',r['threshold']],cwd=LAB)) for r in expected}
cases={(q,e['id']) for q in lookup for e in data['evaluation']}
def stringify(ids): return '、'.join(ids) or '无'
for s in states:
    q,id=s['q'],s['id']
    cases.remove((q,id))
    report=lookup[q]
    e=next(r for r in data['evaluation'] if r['id']==id)
    row=next(r for r in report['cards'] if r['id']==id)
    removed=report['removed']
    assert s['words']==e['words']
    assert s['removed']==f'全库移除 {len(removed)} 张练习卡：'+stringify(removed)+'。'
    assert s['near']=='完整练习库中达到阈值的卡：'+stringify(row['neighbors'])+'。'
    assert s['gold']=='揭开架名：'+row['gold']+'。删减后'+('答对' if row['after_correct'] else '答错')+'。'
    labels=['原库有近邻','原库无近邻','全部考核卡']
    for key,label,cells in zip(('similar','other','all'),labels,s['groups'],strict=True):
        g=report['groups'][key]
        assert cells==[label,*[f"{g[k]}/{g['total']}" if g['total'] else '无题' for k in ('before','after')]]
    ranking=[]
    for t in data['training']:
        common=[w for w in e['words'] if w in t['words']]
        total=len(set(e['words']+t['words']))
        ranking.append((F(len(common),total),t,common,total))
    ranking.sort(key=lambda r:(-r[0],r[1]['id']))
    for (_,t,common,total),shown in zip(ranking,s['matches'],strict=True):
        status='移除' if t['id'] in removed else '保留'
        assert shown==[t['id']+' · '+t['shelf'],'、'.join(t['words']),f'交集：{stringify(common)}。相似度 {len(common)}/{total}，{status}。']
    for phase,shown in zip(('before','after'),s['answers'],strict=True):
        candidates=[v for v in ranking if phase=='before' or v[1]['id'] not in removed]
        if not candidates:
            assert shown==['练习库为空，交空答案。',''] and row[phase] is None
        else:
            _,t,common,total=candidates[0]
            assert shown==[t['id']+' → '+row[phase],f'共同词 {len(common)} 个，合并去重 {total} 个。']
assert not cases and len(states)==120
archive=scratch/'browser.zip'
assert archive.read_bytes()==(dist/'labs/catalog-neighbors'/PUBLIC.name).read_bytes()==PUBLIC.read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual';shots.mkdir(exist_ok=True)
for f in web['screenshots']: shutil.copyfile(ROOT/f,shots/Path(f).name)
out=dict(layouts=24,links=6,exercises=9,searches=3,bookmarks=3,thresholds=len(lookup),states=len(states),
         suggested_answers=len(states)*2,ranked_training_rows=len(states)*len(data['training']),screenshots=len(web['screenshots']),
         zip_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
(HERE/'acceptance.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(out)
