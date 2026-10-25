from pathlib import Path
import json,shutil,subprocess,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='9ca118c947eab0ddc643802b197e53ef697ba970'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
rows=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
      'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
      'docs/zh-cn/models/hunyuan-3d.md','docs/zh-cn/models/hunyuan-video.md','docs/zh-cn/models/hunyuan-image.md',
      'docs/zh-cn/labs/star-surface.md','docs/zh-cn/course/16-multimodal/video-time-evidence.md','docs/zh-cn/resources/memory-ledger.md']
for rel in rows:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/doorway-world-run-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope':'Five world guides, Lab155 formal page, evidence interactions, separate packages and local site verification','goal':'active'},indent=2)+'\n',encoding='utf8')
print(parent)
