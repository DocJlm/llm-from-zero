from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];C=R/'.references/sao-primary-v1';D=Path(__file__).resolve().parent
pages=list(range(1,15))
def render(n):
 out=C/f'view-{n:02d}';args=[shutil.which('pdftoppm'),'-f',str(n),'-singlefile','-r','144','-png',str(C/'paper.pdf'),str(out)]
 p=subprocess.run(args,capture_output=True);out.with_suffix('.stdout.bin').write_bytes(p.stdout);out.with_suffix('.stderr.bin').write_bytes(p.stderr);assert p.returncode==0
 png=out.with_suffix('.png');return {'page':n,'path':png.relative_to(R).as_posix(),'sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'bytes':png.stat().st_size,'exit_code':p.returncode,'stderr':p.stderr.decode('utf-8',errors='replace'),'state':'rendered_not_yet_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(render,pages))
(D/'render-v1.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({'pages':len(rows),'errors':[r for r in rows if r['stderr']]}))
