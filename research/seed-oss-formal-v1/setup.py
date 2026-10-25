from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='07cc82101d7da5e283c8577a7b67e2cce24dc4d9'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/zh-cn/models/seed-thinking.md','docs/zh-cn/course/06-transformer/causal-attention.md','docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md',
 'docs/zh-cn/course/13-inference-deployment/kv-cache.md','docs/zh-cn/course/13-inference-deployment/prefill-and-decode.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-formal-v1/run-command.py',D/'run-command.py');shutil.copyfile(R/'research/seed-formal-v1/pw-run.py',D/'pw-run.py')
text=(R/'research/seed-formal-v1/pw.py').read_text(encoding='utf8').replace('-s=seedformal','-s=seedossformal');(D/'pw.py').write_text(text,encoding='utf8',newline='\n')
(R/'output/playwright/seed-oss-formal').mkdir(parents=True,exist_ok=False)
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Three Seed-OSS/Lab158 formal pages, projection/budget/recovery widgets, original source/downloads and local site verification'},indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
