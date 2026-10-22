from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];C=R/'.references/indexcache-primary-v1';D=Path(__file__).resolve().parent
pages=[1,2,3,4,5,6,7,8,9,12,13,14,15,16,17,18]
def render(n):
 out=C/f'view-{n:02d}';cmd=[shutil.which('pdftoppm'),'-f',str(n),'-singlefile','-r','144','-png',str(C/'paper.pdf'),str(out)]
 p=subprocess.run(cmd,capture_output=True);out.with_suffix('.stdout.bin').write_bytes(p.stdout);out.with_suffix('.stderr.bin').write_bytes(p.stderr);assert p.returncode==0
 image=out.with_suffix('.png');return {'page':n,'path':image.relative_to(R).as_posix(),'sha256':hashlib.sha256(image.read_bytes()).hexdigest(),'exit_code':p.returncode,'stderr':p.stderr.decode('utf-8',errors='replace'),'state_when_rendered':'not_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(render,pages))
(D/'indexcache-render-v1.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({'pages':len(rows),'warnings':[r for r in rows if r['stderr']]}))
