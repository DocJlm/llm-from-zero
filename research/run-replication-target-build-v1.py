from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication-target-build-v1';OUT.mkdir(exist_ok=False)
records=[]
for phase,argv in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    start=time.perf_counter()
    with (OUT/(phase+'.stdout')).open('xb') as stdout,(OUT/(phase+'.stderr')).open('xb') as stderr:
        result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
    records.append({'phase':phase,'command':argv,'exit_code':result.returncode,'seconds':time.perf_counter()-start})
    (OUT/'report.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(records[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
paths=['docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md','docs/zh-cn/labs/replication-target.md',
       'docs/.vitepress/theme/components/ReplicationTargetLab.vue','docs/.vitepress/theme/utils/replication-target.mjs',
       'docs/.vitepress/theme/data/replication-target-examples.json','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js']
(OUT/'inputs.json').write_text(json.dumps([{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths],indent=2)+'\n',encoding='utf-8')
