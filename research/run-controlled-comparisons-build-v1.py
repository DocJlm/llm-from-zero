from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/controlled-comparisons-build-v1';OUT.mkdir(exist_ok=False)
paths=['docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md','docs/zh-cn/labs/controlled-comparisons.md',
       'docs/.vitepress/theme/components/ControlledComparisonLab.vue','docs/.vitepress/theme/utils/controlled-comparisons.mjs',
       'docs/.vitepress/theme/data/controlled-comparisons-examples.json','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js']
inputs=[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
(OUT/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
records=[]
for phase,argv in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    start=time.perf_counter()
    with (OUT/(phase+'.stdout')).open('xb') as stdout,(OUT/(phase+'.stderr')).open('xb') as stderr:
        result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
    records.append({'phase':phase,'command':argv,'exit_code':result.returncode,'seconds':time.perf_counter()-start})
    (OUT/'report.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(records[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
assert all(hashlib.sha256((ROOT/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in inputs)
