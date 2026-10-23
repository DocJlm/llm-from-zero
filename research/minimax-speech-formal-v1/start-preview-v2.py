from pathlib import Path
import json,subprocess,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
cmd=['node','node_modules/vite/bin/vite.js','preview','--config','preview.config.mjs','--host','127.0.0.1','--port','4205','--strictPort']
assert not (D/'preview-v2.log').exists();started=time.time()
with (D/'preview-v2.log').open('xb') as log:
    p=subprocess.Popen(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT)
    (D/'preview-v2-owner.json').write_text(json.dumps({'pid':p.pid,'command':cmd,'cwd':str(R),'port':4205,'started_unix':started},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'preview_pid':p.pid,'port':4205}),flush=True);code=p.wait()
(D/'preview-v2-status.json').write_text(json.dumps({'exit_code':code,'seconds':time.time()-started},indent=2)+'\n',encoding='utf8');raise SystemExit(code)
