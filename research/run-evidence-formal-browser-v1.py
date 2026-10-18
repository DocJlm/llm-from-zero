"""Capture one explicitly authored CLI browser phase without dropping raw failures."""
from pathlib import Path
import json,re,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
assert len(sys.argv)==2 and re.fullmatch('[a-z0-9-]+',sys.argv[1])
phase=sys.argv[1];folder=ROOT/'output/playwright/evidence1618-formal';script=folder/(phase+'.js');output=folder/(phase+'.json');raw=folder/(phase+'-cli.txt')
assert script.is_file() and not output.exists() and not raw.exists()
start=time.perf_counter()
result=subprocess.run(['npx.cmd','--yes','--package','@playwright/cli@0.1.22','playwright-cli','-s=evidence1618formal','--raw','run-code','--filename',str(script)],cwd=ROOT,capture_output=True)
raw.write_bytes(result.stdout+b'\n'+result.stderr)
try:report=json.loads(result.stdout.decode('utf-8'))
except (UnicodeError,json.JSONDecodeError):report={'passed':False,'error':'Non-JSON CLI output; raw retained'}
report.update(cli_exit_code=result.returncode,seconds=time.perf_counter()-start,raw_file=raw.relative_to(ROOT).as_posix())
output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(0 if result.returncode==0 and report.get('passed') else 1)
