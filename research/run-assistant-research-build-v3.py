from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/assistant-research-build-v3';OUT.mkdir(exist_ok=False)
paths=['docs/zh-cn/course/17-independent-research/assistant-research-project.md','docs/zh-cn/labs/assistant-research.md',
       'docs/.vitepress/theme/components/AssistantResearchLab.vue','docs/.vitepress/theme/utils/assistant-research.mjs',
       'docs/.vitepress/theme/data/assistant-research-examples.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/components/ReadingProgress.vue','tests/assistant-research.test.mjs']
inputs=[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
(OUT/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
records=[]
for phase,argv in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    start=time.perf_counter()
    with (OUT/(phase+'.stdout')).open('xb') as stdout,(OUT/(phase+'.stderr')).open('xb') as stderr:
        result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
    records.append(dict(phase=phase,command=argv,exit_code=result.returncode,seconds=time.perf_counter()-start))
    (OUT/'report.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(records[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
assert all(hashlib.sha256((ROOT/e['path']).read_bytes()).hexdigest()==e['sha256'] for e in inputs)
