"""Compare the production controls and actual browser download to the CPU reference."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from reader import HERE, ROOT, PUBLIC, verify

cli, dist = sys.argv[1], Path(sys.argv[2])
scratch = ROOT/'.references/phi-vision-pages'
scratch.mkdir(exist_ok=True)
family, paper, lab = 'models/microsoft-phi','papers/phi-vision-budget','labs/patch-budget'
course = 'course/16-multimodal/image-resolution-and-documents'
options = dict(pages=[paper,lab],terms=['多给图块以后谁受益','一张长标签占几行'],
               scratch='.references/phi-vision-pages',downloadLabel='下载图块预算 CPU 实验包',
               widget='.patch-budget',clipping='.patch-budget,.patch-inputs,.patch-grid,.patch-jumps',
               linkPairs=[[course,paper],[course,lab],[family,paper],[family,lab],[paper,lab],[lab,paper]])


def browser(code,label):
    run = subprocess.run(['node',cli,'-s=phi183','run-code',code],cwd=ROOT,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8',errors='replace').replace('\r\n','\n')
    (scratch/(label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Result\n' not in log or '### Error' in log:
        raise RuntimeError(log[:2200])
    return json.JSONDecoder().raw_decode(log.split('### Result\n')[1].lstrip())[0]


protocol = (ROOT/'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')','browser')
assert not web['errors'] and len(web['layouts'])==16 and len(web['links'])==6
assert len(web['bookmarks'])==len(web['searches'])==2
(HERE/'browser.json').write_bytes((json.dumps(web,ensure_ascii=False,indent=2)+'\n').encode())

expected = {(r['case'],r['maximum']):r for r in json.loads((ROOT/'research/phi-family-v1/patch-budgets.json').read_bytes())}
states = browser((HERE/'controls.js').read_text('utf8'),'controls')
assert len(states)==20
addresses=0
for state in states:
    cap=state['maximum']
    row=expected.pop((state['id'],cap))
    h,w=row['rows'],row['columns']
    n=row['valid']
    assert state['estimate']==f"原图整格估计 {row['floored_cells']}，本图目标预算 {row['budget']}。"
    assert state['grid']==f'有效网格 {h} 行 × {w} 列，缩放后 {h*16} × {w*16} 像素（高 × 宽）。'
    assert state['memory']==f'数组前 {n} 行装图块，随后 {cap-n} 行补齐。'
    assert state['disabled']==(n==cap)
    positions=[1,2,cap,n]+([n+1] if n<cap else [])+[1]
    for position, (displayed, note) in zip(positions,state['notes'],strict=True):
        assert int(displayed)==position
        coordinate=f'网格第 {(position-1)//w+1} 行、第 {(position-1)%w+1} 列，掩码为 1'
        assert note==f"第 {position} 行对应"+(coordinate if position<=n else '补齐行，掩码为 0')+'。'
        addresses+=1
    diagram=state['diagram']
    assert [int(x) for x in diagram['ratio'].split('/')] == [w,h]
    spacing=[float(x) for x in re.findall(r'[\d.]+',diagram['spacing'])]
    if len(spacing)==1: spacing *= 2
    assert abs(spacing[0]-100/w)<.001 and abs(spacing[1]-100/h)<.001
    assert abs(diagram['aspect']/(w/h)-1)<.03
assert not expected
archive=scratch/'browser.zip'
assert web['download']==PUBLIC.name and archive.read_bytes()==PUBLIC.read_bytes()==(dist/'labs/patch-budget'/PUBLIC.name).read_bytes()
assert verify(archive)==json.loads((HERE/'reader.json').read_bytes())
shots=HERE/'visual'
shots.mkdir(exist_ok=True)
for f in web['screenshots']: shutil.copyfile(ROOT/f,shots/Path(f).name)
result=dict(layouts=16,links=6,self_checks=6,bookmarks=2,searches=2,states=len(states),addresses=addresses,
            diagrams=len(states),screenshots=len(web['screenshots']),reader_sha256=json.loads((HERE/'reader.json').read_bytes())['sha256'])
(HERE/'acceptance.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result)
