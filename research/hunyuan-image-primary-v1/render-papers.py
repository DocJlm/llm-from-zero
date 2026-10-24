from pathlib import Path
import json,subprocess,hashlib,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
assert json.loads((D/'extraction-v1.status.json').read_bytes())['exit_code']==0
plan={'dit-v1':[2,4,6,7,8,10,11,16,17,18,19,21,22,23,24,25],'image30-v3':[]}
rows=[]
for name,pages in plan.items():
    dest=C/'papers'/(name+'-render');dest.mkdir(exist_ok=False)
    for n in pages:
        base=dest/f'page-{n:03d}';subprocess.run([shutil.which('pdftoppm'),'-f',str(n),'-l',str(n),'-singlefile','-scale-to','2000','-png',str(C/'papers'/(name+'.pdf')),str(base)],check=True,stdout=subprocess.DEVNULL)
        p=base.with_suffix('.png');rows.append({'paper':name,'page':n,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'rendered_not_viewed'});print({'paper':name,'page':n},flush=True)
with (D/'paper-renderings-v1.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
