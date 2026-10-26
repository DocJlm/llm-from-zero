from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='72009513f268e74a40e6f0122476fafd6200a294'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
       'docs/zh-cn/models/seed-oss.md','docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md','docs/zh-cn/course/11-reinforcement/reasoning-model-pipeline.md',
       'docs/zh-cn/course/15-applications/limited-tools.md','docs/zh-cn/course/17-independent-research/writing-research-reports.md']
for rel in paths:
    dest=D/'before'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,dest)
for name in ['run-command.py','pw-run.py']:shutil.copyfile(R/'research/seed-oss-formal-v1'/name,D/name)
s=(R/'research/seed-oss-formal-v1/pw.py').read_text(encoding='utf8').replace('-s=seedossformal','-s=seedadaptive')
(D/'pw.py').write_text(s,encoding='utf8',newline='\n')
(R/'output/playwright/seed-adaptive-formal').mkdir(parents=True,exist_ok=False)
(R/'.references/seed-adaptive-formal-v1').mkdir(parents=True,exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope':'Three Seed1.6/1.8 and Lab159 formal pages, original decision/evidence/budget widgets, existing portable package and local site verification'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
