from pathlib import Path
import sys,json,subprocess,time
D=Path(__file__).resolve().parent;label=sys.argv[1];command=sys.argv[2:]
assert label.replace('-','').isalnum() and command
log=D/(label+'.log');status=D/(label+'.status.json');assert not log.exists() and not status.exists()
start=time.time()
with log.open('xb') as f:p=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
status.write_text(json.dumps({'command':command,'exit_code':p.returncode,'seconds':time.time()-start,'log':str(log)},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(status.read_text('utf8'));sys.exit(p.returncode)
