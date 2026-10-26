from pathlib import Path
import json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base='4ae336472243752fa0a4ebec79c8d7a1808e9835'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==base
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copyfile(R/rel,p)
for name in ['run-command.py','append-reading.py']:shutil.copyfile(R/'research/seed-21-primary-v1'/name,D/name)
(D/'start.json').write_text(json.dumps({'parent_commit':base,'previous_goal_turn':'progress','goal':'active','formal_content':377,'navigation':7,'scope':'Seed-Coder and Seed Diffusion primary sources; no initial full reading credit','coder_commit':'0a7e8026d77d9d9aebac6fdb55e6eb3a160446c0','coder_arxiv':'2506.03524v2','diffusion_arxiv':'2508.02193v1'},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print('Checkpoint started; acquisition will not imply reading.')
