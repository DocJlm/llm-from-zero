from pathlib import Path
import datetime,json,subprocess,sys,time
D=Path(__file__).resolve().parent;R=D.parents[1];LAB=R/'labs/162-revision-ledger'
label,mode=sys.argv[1:]
if mode=='generate':command=[sys.executable,'-B','-X','utf8','run.py','--output','reference-run']
elif mode=='verify':command=[sys.executable,'-B','-X','utf8','verify_saved.py','reference-run']
elif mode=='bootstrap':command=[sys.executable,'-B','-X','utf8','-c',"import json;from verify_saved import verify;print(json.dumps(verify('reference-run',require_anchor=False)))"]
else:raise ValueError('unknown_mode')
started=time.monotonic()
with (D/(label+'.stdout.txt')).open('xb') as out,(D/(label+'.stderr.txt')).open('xb') as err:
 result=subprocess.run(command,cwd=LAB,stdout=out,stderr=err)
status={'command':command,'cwd':str(LAB),'exit_code':result.returncode,'wall_seconds':time.monotonic()-started,'finished_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
with (D/(label+'.status.json')).open('x',encoding='utf8') as f:json.dump(status,f,indent=2);f.write('\n')
print((D/(label+'.stdout.txt')).read_text('utf8'));print((D/(label+'.stderr.txt')).read_text('utf8'));print(json.dumps(status));sys.exit(result.returncode)
