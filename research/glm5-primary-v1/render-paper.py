"""Render original numbered figures/tables for actual visual reading, not redraws."""
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;C=R/'.references/glm5-primary-v1/paper-v2'
pages=[1,2,3,4,5,6,7,8,10,19,20,23,25,27,28,36,37,38,39]
def render(page):
 prefix=C/f'view-{page:02d}';p=prefix.with_suffix('.png');assert not p.exists()
 args=[shutil.which('pdftoppm'),'-f',str(page),'-l',str(page),'-r','144','-png','-singlefile',str(C/'paper.pdf'),str(prefix)]
 run=subprocess.run(args,capture_output=True)
 prefix.with_suffix('.stdout.bin').write_bytes(run.stdout);prefix.with_suffix('.stderr.bin').write_bytes(run.stderr)
 assert run.returncode==0
 b=p.read_bytes();return {'page':page,'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
  'exit_code':run.returncode,'stderr':run.stderr.decode('utf-8',errors='replace'),'status':'rendered_not_yet_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(render,pages))
(O/'render-batch-1.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'rendered_pages':len(rows),'warnings':[r for r in rows if r['stderr']]}))
