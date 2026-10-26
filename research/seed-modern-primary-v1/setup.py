from pathlib import Path
import datetime,json,shutil,subprocess,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-modern-primary-v1'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='22fb6b6a060b2b261b04953365f198c5e23ff096'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/seed-oss-formal-v1/run-command.py',D/'run-command.py');C.mkdir(exist_ok=False)
sources=json.loads((R/'research/manifests/seed-intake-v1.json').read_bytes())['source_locks'];cards=[]
for name,pages in [('seed1.8',48),('seed2.0',78),('seed2.1',73)]:
 path='.references/seed-intake-v1/papers/'+name+'-card.pdf';row=next(x for x in sources if x['path']==path);assert hashlib.sha256((R/path).read_bytes()).hexdigest()==row['sha256'];cards.append({**row,'pages':pages,'current_reading_status':'unread_at_stage_start'})
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','goal':'active','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Full Seed1.6 official technical article and Seed1.8 48-page model card, source/version/evaluation checks and original adoption; Seed2.0/2.1 remain in full goal and queued','cards':cards,'new_model_calls':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print({'parent':parent,'card_pages':[48,78,73],'reading_credit':0})
