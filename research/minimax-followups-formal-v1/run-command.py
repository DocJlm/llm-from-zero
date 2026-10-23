from pathlib import Path
import sys,json,subprocess,time
D=Path(__file__).resolve().parent;label=sys.argv[1];cmd=sys.argv[2:]
assert label.replace('-','').isalnum() and cmd
log=D/(label+'.log');status=D/(label+'.status.json');assert not log.exists() and not status.exists()
start=time.time()
with log.open('xb') as f:
    process=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
status.write_text(json.dumps({'command':cmd,'exit_code':process.returncode,'seconds':time.time()-start,'log':str(log)},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(status.read_text(encoding='utf8'));sys.exit(process.returncode)
