"""Preserve raw output from the selected build, test or browser command."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'output/playwright/video-generation1616-formal'
FOLDER.mkdir(parents=True,exist_ok=True)
phase=sys.argv[1]
assert re.fullmatch('[a-z0-9-]+',phase)
report=FOLDER/(phase+'.json')
stdout=FOLDER/(phase+'-cli.txt')
stderr=FOLDER/(phase+'-stderr.txt')
assert not any(p.exists() for p in [report,stdout,stderr])
if phase in ('build','tests'):
 command=['cmd','/d','/c','npm.cmd '+('run build' if phase=='build' else 'test')]
elif phase in ('open','close','snapshot'):
 action={'open':'open about:blank','close':'close','snapshot':'snapshot'}[phase]
 command=['cmd','/d','/c','npx.cmd --yes --package @playwright/cli@0.1.22 playwright-cli --session video1616formal '+action]
else:
 assert (FOLDER/(phase+'.js')).is_file()
 command=['cmd','/d','/c',f'npx.cmd --yes --package @playwright/cli@0.1.22 playwright-cli --session video1616formal run-code --filename output/playwright/video-generation1616-formal/{phase}.js']
started=time.monotonic()
with stdout.open('wb') as out,stderr.open('wb') as err:
 result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err)
text=stdout.read_text(encoding='utf8',errors='replace')
record={'passed':result.returncode==0}
if '### Result' in text:
 try:record=json.JSONDecoder().raw_decode(text.split('### Result',1)[1].lstrip())[0]
 except json.JSONDecodeError:record={'passed':False,'error':'Invalid JSON browser result'}
elif phase not in ('build','tests','open','close','snapshot'):
 record={'passed':False,'error':'No JSON browser result; inspect preserved CLI output'}
record.update(cli_exit_code=result.returncode,elapsed_seconds=round(time.monotonic()-started,3),command=command)
record['raw_files']=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (stdout,stderr)]
report.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
if phase in ('open','snapshot'):print(text[:16000])
raise SystemExit(0 if result.returncode==0 and record.get('passed',True) else 1)
