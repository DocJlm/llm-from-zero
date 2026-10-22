"""Render identified figure/table/formula pages; rendering itself is not reading."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];C=R/'.references/glmv-primary-v1/paper-v6';O=Path(__file__).resolve().parent
pages=[1,3,4,5,11,12,15,18,*range(27,41),42]
binary=shutil.which('pdftoppm');assert binary
def render(i):
 prefix=C/f'view-{i:02}';assert not prefix.with_suffix('.png').exists()
 p=subprocess.run([binary,'-f',str(i),'-l',str(i),'-singlefile','-scale-to','1900','-png',str(C/'paper.pdf'),str(prefix)],capture_output=True,timeout=60)
 assert p.returncode==0,(i,p.stderr)
 b=prefix.with_suffix('.png').read_bytes()
 return {'page':i,'path':prefix.with_suffix('.png').relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_when_rendered':'rendered_not_yet_viewed','exit_code':p.returncode,'stderr':p.stderr.decode('utf-8',errors='replace')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(render,pages))
(O/'render-batch-1.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'rendered':len(rows),'pages':pages,'warnings':[r for r in rows if r['stderr']]}))
