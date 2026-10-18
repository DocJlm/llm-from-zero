from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'research/evidence-formal-build-v1';out.mkdir(exist_ok=False)
reports=[]
for label,command in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    start=time.perf_counter()
    with (out/(label+'.stdout')).open('xb') as stdout,(out/(label+'.stderr')).open('xb') as stderr:
        result=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr)
    reports.append({'phase':label,'command':command,'exit_code':result.returncode,'seconds':time.perf_counter()-start})
    (out/'report.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(reports[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
inputs=['docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md','docs/zh-cn/labs/multimodal-evidence-assistant.md','docs/.vitepress/theme/components/EvidenceNotebookLab.vue','docs/.vitepress/theme/utils/evidence-notebook.mjs','docs/.vitepress/theme/data/evidence-notebook-examples.json','docs/.vitepress/theme/data/catalog.json']
(out/'inputs.json').write_text(json.dumps([{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in inputs],indent=2)+'\n',encoding='utf-8')
