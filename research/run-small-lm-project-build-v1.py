from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/small-lm-project-build-v1';OUT.mkdir(exist_ok=False)
paths=['docs/zh-cn/course/17-independent-research/small-language-model-project.md','docs/zh-cn/labs/small-lm-project.md',
       'docs/.vitepress/theme/components/SmallLmProjectLab.vue','docs/.vitepress/theme/utils/small-lm-project.mjs',
       'docs/.vitepress/theme/data/small-lm-project-examples.json','docs/.vitepress/theme/data/catalog.json',
       'docs/.vitepress/theme/index.js','tests/small-lm-project.test.mjs']
inputs=[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
with (OUT/'inputs.json').open('x',encoding='utf-8') as f:json.dump(inputs,f,indent=2);f.write('\n')
records=[]
for phase,argv in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    start=time.perf_counter()
    with (OUT/(phase+'.stdout')).open('xb') as stdout,(OUT/(phase+'.stderr')).open('xb') as stderr:
        result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
    records.append({'phase':phase,'command':argv,'exit_code':result.returncode,'seconds':time.perf_counter()-start})
    with (OUT/'report.json').open('w',encoding='utf-8') as f:json.dump(records,f,indent=2);f.write('\n')
    print(json.dumps(records[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
assert all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in inputs)
