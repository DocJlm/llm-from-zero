from pathlib import Path
import datetime,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='0591448491b5b0e77a9b6244210ada98a82171ad'
assert not list((R/'labs').glob('156-*'))
(R/'labs/156-reservation-translation').mkdir()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
shutil.copyfile(R/'research/hunyuan-mt-code-v1/run-command.py',D/'run-command.py')
shutil.copyfile(R/'research/hunyuan-mt-code-v1/protocol_contract.py',R/'labs/156-reservation-translation/protocol_contract.py')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active','scope':'Original reservation translation data, independent semantic scoring and controlled fixtures; model work follows'},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print('setup complete')
