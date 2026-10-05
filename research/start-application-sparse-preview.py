"""Start the local production preview hidden, with explicit port and observable PID."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import socket
import subprocess
import time

root=Path(__file__).resolve().parents[1]
assert json.loads((root/"research/application-sparse-build.json").read_text(encoding="utf-8"))["exit_code"]==0
target=root/"research/application-sparse-preview.json"
assert not target.exists()
with socket.socket() as probe:
    assert probe.connect_ex(("127.0.0.1",4295)) != 0, "Inspect the existing listener instead of replacing it"
command=[shutil.which("node.exe"),str(root/"node_modules/vite/bin/vite.js"),"preview",
         "--config","preview.config.mjs","--host","127.0.0.1","--port","4295","--strictPort"]
with (root/"research/application-sparse-preview.stdout").open("xb") as out, \
     (root/"research/application-sparse-preview.stderr").open("xb") as err:
    child=subprocess.Popen(command,cwd=root,stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                           creationflags=subprocess.CREATE_NO_WINDOW)
ready=False
for _ in range(40):
    if child.poll() is not None:
        break
    with socket.socket() as probe:
        ready=probe.connect_ex(("127.0.0.1",4295))==0
    if ready:
        break
    time.sleep(0.25)
record={"started_utc":datetime.now(timezone.utc).isoformat(),"pid":child.pid,"command":command,
        "listener_ready":ready,"exit_code_at_observation":child.poll(),"host":"127.0.0.1","port":4295,
        "browser_verification":"pending"}
with target.open("xb") as stream:
    stream.write((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps(record,ensure_ascii=False))
if not ready:
    raise SystemExit("Preview not ready; inspect this PID and logs before any restart")
