import json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-reporting-build-v1';OUT.mkdir(exist_ok=False)
rows=[]
for phase,cmd in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    started=time.perf_counter()
    with (OUT/(phase+'.stdout')).open('wb') as stdout,(OUT/(phase+'.stderr')).open('wb') as stderr:
        p=subprocess.run(cmd,cwd=ROOT,stdout=stdout,stderr=stderr)
    rows.append({'phase':phase,'command':cmd,'exit_code':p.returncode,'seconds':time.perf_counter()-started})
    (OUT/'report.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(rows[-1]),flush=True)
    if p.returncode:raise SystemExit(p.returncode)
