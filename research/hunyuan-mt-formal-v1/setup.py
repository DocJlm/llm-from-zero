from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='c222d26b4b2ae4cbb75ede05f5f169891d4843e1'
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
rows=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
      'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/hunyuan-dense.md',
      'docs/zh-cn/course/10-finetuning/small-sft-training.md','docs/zh-cn/course/13-inference-deployment/quantization-methods.md',
      'docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md','docs/zh-cn/resources/memory-ledger.md']
for rel in rows:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/reservation-translation-ptq-v1/run-command.py',D/'run-command.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'scope':'Translation family, three paper guides, Lab156 formal page, three arithmetic/contract interactions and local reading verification','goal':'active',
 'upstream_training_run':False,'new_model_training':False,'new_API_calls':False},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(parent)
