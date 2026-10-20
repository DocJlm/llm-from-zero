from pathlib import Path
import json,re,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
assert len(sys.argv)==2 and re.fullmatch('[a-z0-9-]+',sys.argv[1])
phase=sys.argv[1];folder=ROOT/'output/playwright/assistant1709-formal'
script=folder/(phase+'.js');report=folder/(phase+'.json')
assert script.is_file() and not report.exists() and not (folder/(phase+'.stdout')).exists()
started=time.perf_counter()
r=subprocess.run(['npx.cmd','--no-install','--package','@playwright/cli@0.1.22','playwright-cli','-s=assistant1709formal',
                  '--raw','run-code','--filename',str(script)],cwd=ROOT,capture_output=True)
(folder/(phase+'.stdout')).write_bytes(r.stdout);(folder/(phase+'.stderr')).write_bytes(r.stderr)
try:data=json.loads(r.stdout.decode('utf-8'))
except (UnicodeError,json.JSONDecodeError):data=dict(passed=False,error='raw CLI output is not valid JSON; original stdout retained')
data.update(cli_exit_code=r.returncode,seconds=time.perf_counter()-started)
with report.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:data[k] for k in ['passed','error','counts','shots','cli_exit_code','seconds'] if k in data},ensure_ascii=False))
raise SystemExit(0 if r.returncode==0 and data.get('passed') else 1)
