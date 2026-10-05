"""Record a single production build without losing the original combined log."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

root=Path(__file__).resolve().parents[1]
log=root/"research/application-rag-eval-build.log"
target=root/"research/application-rag-eval-build.json"
assert not log.exists() and not target.exists()
command=["cmd.exe","/d","/c","npm.cmd","run","build"]
started=datetime.now(timezone.utc).isoformat()
then=time.monotonic()
print("Production build started; full output is saved to research/application-rag-eval-build.log",flush=True)
with log.open("xb") as stream:
    child=subprocess.run(command,cwd=root,stdout=stream,stderr=subprocess.STDOUT)
raw=log.read_bytes()
result={"command":command,"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds":time.monotonic()-then,"exit_code":child.returncode,
        "log":{"path":log.relative_to(root).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}
with target.open("xb") as stream:
    stream.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps(result,ensure_ascii=False))
print("\n".join(raw.decode("utf-8",errors="replace").splitlines()[-14:]))
raise SystemExit(child.returncode)
