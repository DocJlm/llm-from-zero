from pathlib import Path
import sys,json,subprocess,time,datetime
D=Path(__file__).resolve().parent;label=sys.argv[1];command=sys.argv[2:]
assert label.replace('-','').isalnum() and command
log=D/(label+'.log');status=D/(label+'.status.json');assert not log.exists() and not status.exists()
start=time.monotonic()
with log.open('xb') as f:p=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
with status.open('x',encoding='utf8',newline='\n') as f:json.dump({'command':command,'exit_code':p.returncode,'seconds':time.monotonic()-start,'finished_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'log':str(log)},f,ensure_ascii=False,indent=2);f.write('\n')
print(status.read_text('utf8'));sys.exit(p.returncode)
