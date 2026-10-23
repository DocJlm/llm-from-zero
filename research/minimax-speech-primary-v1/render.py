from pathlib import Path
import subprocess,shutil,hashlib,json,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-speech-primary-v1';out=C/'paper/rendered';out.mkdir();start=time.time()
p=subprocess.run([shutil.which('pdftoppm'),'-r','110','-png',str(C/'paper/paper-v1.pdf'),str(out/'page')],capture_output=True)
files=[{'path':x.relative_to(R).as_posix(),'sha256':hashlib.sha256(x.read_bytes()).hexdigest(),'state':'rendered_not_viewed'} for x in sorted(out.glob('*.png'))]
(D/'render.json').write_text(json.dumps({'exit_code':p.returncode,'seconds':time.time()-start,'pages':len(files),'files':files,'stderr':p.stderr.decode(errors='replace')},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'exit_code':p.returncode,'pages':len(files)}));raise SystemExit(p.returncode)
