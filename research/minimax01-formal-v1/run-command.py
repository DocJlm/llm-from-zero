from pathlib import Path
import subprocess,sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;label=sys.argv[1];out=D/(label+'.log');assert not out.exists()
p=subprocess.run(sys.argv[2:],cwd=R,capture_output=True);out.write_bytes(p.stdout+p.stderr)
(D/(label+'.status.json')).write_text(json.dumps({'command':sys.argv[2:],'exit_code':p.returncode,'log':out.relative_to(R).as_posix()},indent=2)+'\n',encoding='utf8')
text=(p.stdout+p.stderr).decode('utf8',errors='replace');print(text[-6500:]);raise SystemExit(p.returncode)
