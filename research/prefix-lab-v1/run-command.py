from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;label=sys.argv[1];assert label and '/' not in label and '\\' not in label;out=D/(label+'.log');assert not out.exists()
p=subprocess.run(sys.argv[2:],cwd=R,capture_output=True);out.write_bytes(p.stdout+p.stderr);(D/(label+'.status.json')).write_text(json.dumps({'command':sys.argv[2:],'exit_code':p.returncode},indent=2)+'\n',encoding='utf8');print((p.stdout+p.stderr).decode('utf8',errors='replace')[-6000:]);raise SystemExit(p.returncode)
