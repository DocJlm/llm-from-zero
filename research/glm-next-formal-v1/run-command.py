"""Capture real command output and elapsed time without inventing training logs."""
from pathlib import Path
import json,subprocess,sys,time
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
label=sys.argv[1];log=O/(label+'.log');result=O/(label+'-result.json');assert not log.exists() and not result.exists()
args=sys.argv[2:];start=time.monotonic();print('running '+label,flush=True)
with log.open('wb') as f:p=subprocess.run(args,cwd=R,stdout=f,stderr=subprocess.STDOUT)
value={'command':args,'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-start,'log':str(log.relative_to(R))}
result.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(value));raise SystemExit(p.returncode)
