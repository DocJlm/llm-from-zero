"""Execute one named Playwright CLI phase and preserve the exact result."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/reporting1710-formal'
phase=sys.argv[1]
assert phase.replace('-','').isalnum()
source=OUT/(phase+'.js');assert source.is_file()
for ext in ['stdout','stderr','json']:
    assert not (OUT/(phase+'.'+ext)).exists(),'phase already recorded'
cmd=['npx.cmd','--no-install','--package','@playwright/cli@0.1.22','playwright-cli','-s=reporting1710formal','--raw','run-code','--filename',str(source)]
start=time.perf_counter()
with (OUT/(phase+'.stdout')).open('wb') as out,(OUT/(phase+'.stderr')).open('wb') as err:
    p=subprocess.run(cmd,cwd=ROOT,stdout=out,stderr=err,timeout=180)
raw=(OUT/(phase+'.stdout')).read_text('utf-8')
try:result=json.loads(raw)
except json.JSONDecodeError:result={'passed':False,'parse_error':True,'stdout_tail':raw[-5000:]}
record={'phase':phase,'argv':cmd,'exit_code':p.returncode,'seconds':time.perf_counter()-start,'result':result}
(OUT/(phase+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'phase':phase,'exit_code':p.returncode,'seconds':record['seconds'],'result':result},ensure_ascii=False))
assert p.returncode==0 and isinstance(result,dict) and result.get('passed'), 'browser phase failed; inspect preserved output'
