import datetime,hashlib,json,subprocess,sys,time
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1]
label,script=sys.argv[1:];p=D/script;start=time.monotonic()
r=subprocess.run([sys.executable,'-B','-X','utf8',str(p)],cwd=R,capture_output=True)
(D/(label+'.stdout.txt')).write_bytes(r.stdout);(D/(label+'.stderr.txt')).write_bytes(r.stderr)
status=dict(exit_code=r.returncode,wall_seconds=time.monotonic()-start,finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),script=p.relative_to(R).as_posix(),script_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
with (D/(label+'.status.json')).open('x',encoding='utf8') as f:json.dump(status,f,indent=2);f.write('\n')
print(r.stdout.decode('utf8'));print(r.stderr.decode('utf8'));print(json.dumps(status));sys.exit(r.returncode)
