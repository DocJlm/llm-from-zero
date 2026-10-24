from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head=='46ac6906607a320b80d9172b82e9ed2eeb5bebaf'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
untracked=[p.decode() for p in subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).split(b'\0') if p];assert all(p.startswith('research/hunyuan-ocr-formal-v1/') for p in untracked)
files=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json']
backlinks=['models/index.md','papers/index.md','labs/index.md','models/hunyuan-hy4.md','course/16-multimodal/image-inputs.md','course/16-multimodal/visual-evidence-evaluation.md','course/06-transformer/positional-information.md','course/04-neural-networks/loss-input-contracts.md','labs/rule-drafts.md']
for name in files+['docs/zh-cn/'+n for n in backlinks]:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['model-candidate.md','paper-ocr10-candidate.md','paper-ocr15-candidate.md']:shutil.copyfile(R/'research/hunyuan-ocr-integration-v1'/name,D/name)
shutil.copyfile(R/'research/faithful-cells-recovery-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'date':'2026-10-24','parent_commit':head,'previous_goal_turn':'progress','goal':'active','scope':'Four formal OCR pages, two original interactions and full local site acceptance','formal_before':333,'formal_target':337,'navigation':7,'new_agents':0,'backlink_files':backlinks},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(head)
