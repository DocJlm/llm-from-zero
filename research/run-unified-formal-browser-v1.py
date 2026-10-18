"""Run one observed-UI phase against the isolated local production preview."""
from pathlib import Path
import json,re,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2 or not re.fullmatch(r'[a-z0-9-]+',sys.argv[1]):raise SystemExit('one ASCII phase required')
phase=sys.argv[1];folder=ROOT/'output/playwright/unified1617-formal'
script=folder/(phase+'.js');output=folder/(phase+'.json');raw=folder/(phase+'-cli.txt')
assert script.is_file() and not output.exists() and not raw.exists()
started=time.perf_counter()
command=['npx.cmd','--yes','--package','@playwright/cli@0.1.22','playwright-cli','-s=unified1617formal','--raw','run-code','--filename',str(script)]
result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
raw.write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
try:report=json.loads(result.stdout)
except json.JSONDecodeError:report={'passed':False,'error':'No JSON result; preserved raw output'}
report['cli_exit_code']=result.returncode;report['elapsed_seconds']=time.perf_counter()-started
report['raw_file']=raw.relative_to(ROOT).as_posix()
output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
raise SystemExit(0 if result.returncode==0 and report.get('passed',False) else 1)
