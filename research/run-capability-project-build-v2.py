from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/capability-project-build-v2';OUT.mkdir(exist_ok=False)
paths=['docs/zh-cn/course/17-independent-research/capability-improvement-project.md','docs/zh-cn/labs/capability-project.md',
       'docs/.vitepress/theme/components/CapabilityProjectLab.vue','docs/.vitepress/theme/utils/capability-project.mjs',
       'docs/.vitepress/theme/data/capability-project-examples.json','docs/.vitepress/theme/index.js','tests/capability-project.test.mjs']
inputs=[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
with (OUT/'inputs.json').open('x',encoding='utf-8') as f:json.dump(inputs,f,indent=2);f.write('\n')
records=[]
for phase,argv in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    t=time.perf_counter()
    with (OUT/(phase+'.stdout')).open('xb') as stdout,(OUT/(phase+'.stderr')).open('xb') as stderr:
        r=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
    records.append({'phase':phase,'command':argv,'exit_code':r.returncode,'seconds':time.perf_counter()-t})
    with (OUT/'report.json').open('w',encoding='utf-8') as f:json.dump(records,f,indent=2);f.write('\n')
    print(json.dumps(records[-1]),flush=True)
    if r.returncode:raise SystemExit(r.returncode)
assert all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in inputs)
