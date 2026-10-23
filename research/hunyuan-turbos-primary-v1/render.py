from pathlib import Path
import subprocess,shutil,json,hashlib,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1';exe=shutil.which('pdftoppm');assert exe
jobs=[('TurboS/report-github.pdf',p,150 if p in [7,14,15,26] else 120) for p in [1,4,5,7,8,14,15,16,17,26]]
def render(job):
 name,p,dpi=job;pdf=C/name;out=pdf.with_suffix('')/f'view-{p:02}';assert not out.with_suffix('.png').exists();subprocess.run([exe,'-f',str(p),'-l',str(p),'-r',str(dpi),'-singlefile','-png',str(pdf),str(out)],check=True,capture_output=True);f=out.with_suffix('.png');return {'pdf':pdf.relative_to(R).as_posix(),'page':p,'dpi':dpi,'path':f.relative_to(R).as_posix(),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'visual_read':'not_yet_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(render,jobs))
with (D/'rendered-pages.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print({'rendered':len(rows),'visual_credit':0})
