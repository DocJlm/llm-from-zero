from pathlib import Path
import json, subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert head=='5af882028ad2257e06e07c2c12dbe49fe2e6e59d'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
backlinks=['models/index.md','papers/index.md','labs/index.md','models/hunyuan-image.md','course/16-multimodal/video-generation.md','course/16-multimodal/video-time-evidence.md','course/16-multimodal/flow-matching.md','labs/video-generation.md']
files=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+['docs/zh-cn/'+p for p in backlinks]
for name in files:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/name).read_bytes())
for name in ['models/hunyuan-video.md','papers/hunyuan-video.md','papers/hunyuan-video15.md','labs/turning-boat.md']:
    assert not (R/'docs/zh-cn'/name).exists()
with (D/'run-command.py').open('xb') as f:f.write((R/'research/turning-boat-recovery-v1/run-command.py').read_bytes())
data={'date':'2026-10-25','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Video model, two paper readings, Lab152, two Vue interactions and local website acceptance','formal_before':341,'formal_target':345,'navigation':7,'backlink_files':backlinks,'new_agents':0,'new_neural_calls':0,'GPU':0,'inference_APIs':0,'new_dependencies':0,'fees':0}
(D/'start.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(data)
