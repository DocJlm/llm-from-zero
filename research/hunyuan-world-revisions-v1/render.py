from pathlib import Path
import subprocess,shutil,sys,json,hashlib,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/hunyuan-world-revisions-v1';P=R/'.references/hunyuan-world-history-v1/papers'
label=sys.argv[1];tasks=[]
for spec in sys.argv[2:]:
    name,nums=spec.split(':');tasks.extend((name,int(n)) for n in nums.split(','))
def render(task):
    name,n=task;out=C/'rendered'/name/f'{n:03d}';out.parent.mkdir(parents=True,exist_ok=True)
    assert not out.with_suffix('.png').exists()
    subprocess.run([shutil.which('pdftoppm'),'-f',str(n),'-l',str(n),'-r','120','-singlefile','-png',str(P/(name+'.pdf')),str(out)],check=True,capture_output=True)
    p=out.with_suffix('.png');return {'paper':name,'page':n,'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,
           'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'rendered_not_yet_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(render,tasks))
with (D/(label+'.json')).open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print('Rendered',len(rows),'pages')
