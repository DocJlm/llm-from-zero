from pathlib import Path
import json,subprocess,hashlib,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1';dest=C/'papers/image30-v3-render';assert dest.is_dir();rows=[]
for n in [2,4,6,7,8,9,10,11,12,13]:
    base=dest/f'page-{n:03d}';p=base.with_suffix('.png');assert not p.exists()
    subprocess.run([shutil.which('pdftoppm'),'-f',str(n),'-l',str(n),'-singlefile','-scale-to','2000','-png',str(C/'papers/image30-v3.pdf'),str(base)],check=True,stdout=subprocess.DEVNULL)
    rows.append({'paper':'image30-v3','page':n,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'rendered_not_viewed'});print(n,flush=True)
with (D/'image30-renderings-v1.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
