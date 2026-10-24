from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1';pdf=C/'papers/ocr10-v2.pdf';dest=C/'papers/ocr10-v2-render';dest.mkdir(exist_ok=False);rows=[]
for n in [1,3,5,8,10,11,12,13,18,20,21,26,31,32]:
 base=dest/f'page-{n:03d}';subprocess.run([shutil.which('pdftoppm'),'-f',str(n),'-l',str(n),'-singlefile','-scale-to','2000','-png',str(pdf),str(base)],check=True,stdout=subprocess.DEVNULL);p=base.with_suffix('.png');rows.append({'page':n,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'rendered_not_viewed'});print(n,flush=True)
with (D/'ocr10-rendered-pages.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
