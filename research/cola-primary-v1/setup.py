from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='aef01f14b7c8e918a89a3f41587b6e5431439d46'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    dst=D/'before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(R/rel,dst)
for name in ['run-command.py','append-reading.py']:shutil.copyfile(R/'research/stable-diffcoder-primary-v1'/name,D/name)
m=json.loads((R/'research/manifests/stable-diffcoder-primary-v1.json').read_bytes())
reused=[x for x in m['primary_sources']+m['derived_files'] if '/cola-v1/' in x['path'] or x['path'].endswith('/cola-v1.pdf')]
for x in reused:assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256']
(D/'reused-sources.json').write_text(json.dumps({'files':reused,'prior_reading':'research/reading/cola-initial-v1.jsonl'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
(D/'start.json').write_text(json.dumps({'parent_commit':BASE,'previous_goal_turn':'progress','goal':'active','formal_content':381,'navigation':7,'paper':'2605.06548v1','prior_text_read':[1,2,3,4],'prior_original_pages_read':[],'repository_commit':'7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c','new_full_paper_credit_at_start':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Reused verified Cola files',len(reused),'prior text only p1-4.')
