from pathlib import Path
import json,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
label=sys.argv[1];log=D/(label+'.log');result=D/(label+'-result.json');assert not log.exists() and not result.exists()
args=sys.argv[2:];start=time.monotonic();print('running '+label,flush=True)
with log.open('wb') as f:p=subprocess.run(args,cwd=R,stdout=f,stderr=subprocess.STDOUT)
record={'command':args,'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-start,'log':log.relative_to(R).as_posix()}
result.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(record));raise SystemExit(p.returncode)
