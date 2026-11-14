"""Compare both rendered diagrams at every crop step to exact rational CPU coordinates."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from reader import HERE, LAB, PUBLIC, ROOT, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT/'.references/crop-coordinates-pages'
scratch.mkdir(exist_ok=True)
paper, lab = 'papers/glimmer-grounding','labs/crop-coordinates'
visual, resolution = 'course/16-multimodal/visual-evidence-evaluation','course/16-multimodal/image-resolution-and-documents'
opts = dict(pages=[paper,lab],clipping='.crop-lab,.crop-panels,.crop-options,.crop-readout',widget='.crop-lab',
            scratch='.references/crop-coordinates-pages',downloadLabel='下载平面图裁切 CPU 实验包',
            terms=['一次点击怎样变成一分','平面图裁切实验'],
            linkPairs=[[visual,paper],[visual,lab],[resolution,lab],[paper,lab],[lab,paper],['models/meta-muse',paper]])


def browser(code, label):
    r = subprocess.run(['node',cli,'-s=crop181','run-code',code],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log = r.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(label+'.log')).write_bytes(log.encode())
    if r.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:1800])
    result,_ = json.JSONDecoder().raw_decode(log.split('### Result\n')[1].lstrip())
    (HERE/(label+'.json')).write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode())
    return result


protocol=(ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web=browser('async page => ('+protocol+')(page,'+json.dumps(opts)+')','browser')
assert len(web['layouts'])==16 and len(web['links'])==6 and len(web['bookmarks'])==len(web['searches'])==2
assert not web['errors'] and web['download']==PUBLIC.name
states=browser((HERE/'controls.js').read_text('utf8'),'controls')
plans=json.loads((LAB/'plans.json').read_bytes())
scores={}
for rule, args in [('half',[]),('closed',['--include-far-edges'])]:
    scores[rule]=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8','run.py',*args],cwd=LAB))


def converted(rect, point):
    return [F(rect[j])+F(u,1000)*(rect[j+2]-rect[j]) for j,u in enumerate(point)]


def relative(rect, coords):
    l,t,r,b=rect
    return [(coords[0]-l)*100/(r-l),(coords[1]-t)*100/(b-t)]


def box(rect, coords):
    l,t,r,b=coords
    return [*relative(rect,[l,t]),(r-l)*100/(rect[2]-rect[0]),(b-t)*100/(rect[3]-rect[1])]


def compare(actual, expected):
    if expected is None:
        assert actual is None
    else:
        assert all(abs(float(b)-a)<0.00012 for a,b in zip(actual,expected,strict=True)), (actual,expected)


def pair(x,y):
    return '('+', '.join(format(float(v),'.10f').rstrip('0').rstrip('.') for v in (x,y))+')'


seen=set()
for s in states:
    pi,ai,rule,i=s['p'],s['a'],s['rule'],s['step']
    key=(pi,ai,rule,i)
    assert key not in seen
    seen.add(key)
    p=plans[pi]
    attempt=p['attempts'][ai]
    frames=[[F(0),F(0),*map(F,p['size'])]]
    for w in attempt['windows']:
        parent=frames[-1]
        frames.append([*converted(parent,w[:2]),*converted(parent,w[2:])])
    row=scores[rule]['plans'][pi]
    q=row['points'][ai]
    pos=[F(q['x']),F(q['y'])]
    assert s['frame']=='本步在原图上从 '+pair(*frames[i][:2])+' 到 '+pair(*frames[i][2:])+'。'
    assert s['active']==('整张原图' if i==0 else f'第 {i} 次裁切后')
    assert s['answer']=='最终提交的局部千分位 '+pair(*attempt['point'])+' 对应原图 '+pair(*pos)+'，'+('命中' if q['inside'] else '未命中')+'。'
    hits=[r['hits'] for r in scores[rule]['plans']]
    assert s['summary']==f'本图 {hits[pi]}/4 次命中。全部提交中有 {sum(hits)}/16 次命中，有 {sum(h>0 for h in hits)}/4 张图至少命中一次。'
    for panel,view,outline in zip(s['panels'],[frames[0],frames[i]],[frames[i],frames[i+1] if i+1<len(frames) else None],strict=True):
        compare(panel['point'],relative(view,pos))
        compare(panel['target'],box(view,p['target']))
        compare(panel['outline'],box(view,outline) if outline is not None else None)
assert len(seen)==sum((1+len(a['windows']))*2 for p in plans for a in p['attempts'])
archive=scratch/'browser.zip'
assert archive.read_bytes()==(dist/'labs/crop-coordinates'/PUBLIC.name).read_bytes()==PUBLIC.read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for f in web['screenshots']:
    shutil.copyfile(ROOT/f,shots/Path(f).name)
assert len(web['screenshots'])==4
out=dict(controls=len(states),diagram_states=2*len(states),submissions=16,edge_rules=2,layouts=16,links=6,
         searches=2,bookmarks=2,exercises=6,archive_sha256=sha256(archive.read_bytes()).hexdigest(),
         screenshots={Path(f).name:sha256((ROOT/f).read_bytes()).hexdigest() for f in web['screenshots']})
(HERE/'acceptance.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(out)
