from pathlib import Path
import json,shutil,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base='4f047011c9532d66d990d859b34b6c782a3b51ac'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/zh-cn/models/seed-2x-agents.md','docs/zh-cn/course/08-data-pretraining/data-mixtures.md','docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md']
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-code-companion-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':base,'previous_goal_turn':'progress','goal':'active','formal_content':377,'navigation':7,'before_paths':paths,'candidate_lock':'research/seed-code-companion-v1/content-check.json','companion_lock':'research/seed-code-companion-v1/lab-source-lock.json','source_manifest':'research/manifests/seed-code-primary-v1.json','new_full_paper_credit':0,'new_Datawhale_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
