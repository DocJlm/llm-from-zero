from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='399c4ff7e85785b4f8630de0034c08268277cab7'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R)
untracked=[p.decode('utf8') for p in subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).split(b'\0') if p];assert all(p.startswith('research/hunyuan-image-formal-v1/') for p in untracked)
backlinks=['models/index.md','papers/index.md','labs/index.md','models/hunyuan-ocr.md','models/hunyuan-a13b.md','course/16-multimodal/image-diffusion.md','course/16-multimodal/latent-image-generation.md','course/16-multimodal/diffusion-transformer.md','course/16-multimodal/flow-matching.md','course/16-multimodal/unified-multimodal.md','labs/unified-multimodal.md']
files=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']+['docs/zh-cn/'+p for p in backlinks]
for name in files:
    p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes((R/name).read_bytes())
for name in ['model-hunyuan-image.md','paper-hunyuan-dit.md','paper-hunyuan-image30.md']:shutil.copyfile(R/'research/hunyuan-image-code-v1/candidates'/name,D/name)
for name in ['models/hunyuan-image.md','papers/hunyuan-dit.md','papers/hunyuan-image30.md','labs/preserve-edits.md']:assert not (R/'docs/zh-cn'/name).exists()
shutil.copyfile(R/'research/preserve-edits-recovery-v1/run-command.py',D/'run-command.py')
data={'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Four formal image pages, two original Vue interactions, local reader acceptance','formal_before':337,'formal_target':341,'navigation':7,'new_agents':0,'new_neural_calls':0,'GPU':0,'inference_APIs':0,'new_dependencies':0,'fees':0,'backlink_files':backlinks}
(D/'start.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(data)
