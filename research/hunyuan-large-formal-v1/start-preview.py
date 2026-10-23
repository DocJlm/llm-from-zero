from pathlib import Path
import json,subprocess,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
command=['node','node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--host','127.0.0.1','--port','4206','--strictPort']
start=time.time()
with (D/'preview.log').open('xb') as log:
 process=subprocess.Popen(command,cwd=R,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 (D/'preview-owner.json').write_text(json.dumps({'pid':process.pid,'command':command,'cwd':str(R),'port':4206,'started_unix':start},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print({'pid':process.pid,'port':4206},flush=True);code=process.wait()
(D/'preview-status.json').write_text(json.dumps({'exit_code':code,'seconds':time.time()-start},indent=2)+'\n',encoding='utf8');raise SystemExit(code)
