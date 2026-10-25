from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='8db965bad79ad3cf9b00a653e0c90b4db91f66ce'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md',
 'docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md',
 'docs/zh-cn/course/11-reinforcement/controlling-policy-changes.md',
 'docs/zh-cn/course/11-reinforcement/small-reward-training.md',
 'docs/zh-cn/course/11-reinforcement/rl-resource-costs.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/warehouse-route-queue-v1/run-command.py',D/'run-command.py')
shutil.copyfile(R/'research/hunyuan-mt-formal-v1/pw-run.py',D/'pw-run.py')
text=(R/'research/hunyuan-mt-formal-v1/pw.py').read_text(encoding='utf8').replace('hunyuanmtformal','seedformal')
(D/'pw.py').write_text(text,encoding='utf8',newline='\n')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active',
 'started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Three Seed/Thinking/Lab157 formal pages, interactions, bounded downloads and local site verification'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
