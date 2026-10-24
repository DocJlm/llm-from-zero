from pathlib import Path
import json,subprocess,time,socket
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert json.loads((D/'build-v1.status.json').read_bytes())['exit_code']==0
with socket.socket() as probe:probe.bind(('127.0.0.1',4211))
command=['node','node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--host','127.0.0.1','--port','4211','--strictPort'];started=time.time()
with (D/'preview-v1.log').open('xb') as log:
    process=subprocess.Popen(command,cwd=R,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    (D/'preview-owner-v1.json').write_text(json.dumps({'pid':process.pid,'command':command,'cwd':str(R),'port':4211,'started_unix':started},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print({'pid':process.pid,'port':4211},flush=True);code=process.wait()
(D/'preview-status-v1.json').write_text(json.dumps({'exit_code':code,'seconds':time.time()-started},indent=2)+'\n',encoding='utf8');raise SystemExit(code)
