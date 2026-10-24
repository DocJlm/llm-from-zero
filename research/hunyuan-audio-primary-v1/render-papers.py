from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-primary-v1/papers'
assert json.loads((D/'extraction-v1.status.json').read_bytes())['exit_code']==0
plan={'foley-v1':[3,4,5,6,7,10,11,12],'auk-v1':[1,3,5,8,9,10,11,12,13,14,15,16,17,18,19,20,29,30,31]}
def render(item):
 name,n=item;out=C/(name+'-render')/f'page-{n:03d}';out.parent.mkdir(exist_ok=True)
 assert not out.with_suffix('.png').exists()
 subprocess.run([shutil.which('pdftoppm'),'-f',str(n),'-l',str(n),'-singlefile','-scale-to','2200','-png',str(C/(name+'.pdf')),str(out)],check=True,stdout=subprocess.DEVNULL)
 p=out.with_suffix('.png');return {'paper':name,'page':n,'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'rendered_not_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(render,[(name,n) for name,pages in plan.items() for n in pages]))
with (D/'paper-renderings.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print({'rendered_pages':len(rows),'not_automatically_read':True})
