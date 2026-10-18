from pathlib import Path
import subprocess,time,json,hashlib
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'research/research-question-build-v1';out.mkdir(exist_ok=False)
records=[]
for phase,cmd in [('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]:
    start=time.perf_counter()
    with (out/(phase+'.stdout')).open('xb') as stdout,(out/(phase+'.stderr')).open('xb') as stderr:r=subprocess.run(cmd,cwd=ROOT,stdout=stdout,stderr=stderr)
    records.append({'phase':phase,'command':cmd,'exit_code':r.returncode,'seconds':time.perf_counter()-start});(out/'report.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8');print(json.dumps(records[-1]),flush=True)
    if r.returncode:raise SystemExit(r.returncode)
paths=['docs/zh-cn/course/17-independent-research/formulating-research-questions.md','docs/zh-cn/labs/research-question.md','docs/.vitepress/theme/components/ResearchQuestionLab.vue','docs/.vitepress/theme/utils/research-question.mjs','docs/.vitepress/theme/data/research-question-examples.json','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js']
(out/'inputs.json').write_text(json.dumps([{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths],indent=2)+'\n',encoding='utf-8')
