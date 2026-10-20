from pathlib import Path
import json,re,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
assert len(sys.argv)==2 and re.fullmatch('[a-z0-9-]+',sys.argv[1])
phase=sys.argv[1];folder=ROOT/'output/playwright/replication1703-formal';script=folder/(phase+'.js');report=folder/(phase+'.json')
assert script.is_file() and not report.exists() and not (folder/(phase+'.stdout')).exists()
start=time.perf_counter();result=subprocess.run(['npx.cmd','--yes','--package','@playwright/cli@0.1.22','playwright-cli','-s=replication1703formal','--raw','run-code','--filename',str(script)],cwd=ROOT,capture_output=True)
(folder/(phase+'.stdout')).write_bytes(result.stdout);(folder/(phase+'.stderr')).write_bytes(result.stderr)
try:data=json.loads(result.stdout.decode('utf-8'))
except (UnicodeError,json.JSONDecodeError):data={'passed':False,'error':'raw CLI output retained; not valid JSON'}
data.update(cli_exit_code=result.returncode,seconds=time.perf_counter()-start);report.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(data,ensure_ascii=False,indent=2));raise SystemExit(0 if result.returncode==0 and data.get('passed') else 1)
