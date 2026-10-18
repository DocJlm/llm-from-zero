"""Run a named local formal-page Playwright phase and preserve the actual output."""
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2 or not re.fullmatch(r'[a-z0-9-]+',sys.argv[1]):raise SystemExit('Pass one ASCII phase name')
phase=sys.argv[1]
folder=ROOT/'output/playwright/flow1615-formal'
script=folder/(phase+'.js');output=folder/(phase+'.json');log=folder/(phase+'-cli.txt')
assert script.is_file() and not output.exists() and not log.exists()
command=f'npx --yes --package @playwright/cli@0.1.22 playwright-cli --session flow1615formal run-code --filename output/playwright/flow1615-formal/{phase}.js'
result=subprocess.run(['cmd','/d','/c',command],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
log.write_bytes((result.stdout+'\n'+result.stderr).encode('utf8'))
if '### Result' in result.stdout:
    report,_=json.JSONDecoder().raw_decode(result.stdout.split('### Result',1)[1].lstrip())
else:report={'passed':False,'error':'CLI returned no JSON result; inspect preserved output'}
report['cli_exit_code']=result.returncode
output.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print(json.dumps(report,ensure_ascii=False))
raise SystemExit(0 if result.returncode==0 and report.get('passed',True) else 1)
