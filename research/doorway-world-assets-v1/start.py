from pathlib import Path
import datetime,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='93f420f83515fa2f0163c7831991c3c922a6b3de'
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/155-doorway-world/README.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
shutil.copyfile(R/'research/doorway-world-core-v1/run-command.py',D/'run-command.py')
module=R/'labs/155-doorway-world/doorway_assets';module.mkdir(exist_ok=False)
old=R/'labs/154-star-surface/star3d_assets/spatial.py';shutil.copyfile(old,module/'spatial.py')
source={'path':old.relative_to(R).as_posix(),'sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'bytes':old.stat().st_size,
        'scope':'full own-project source read; BVH ray and nearest-point reuse; no Lab154 truth or field generator copied',
        'license':'Project LICENSE.md CC BY-NC-SA4.0; original source retained unchanged'}
(D/'reuse-source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'previous_goal_turn':'progress','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope':'Lab155 persistent assets and independent readback scoring','goal':'active'},indent=2)+'\n',encoding='utf8')
print(parent)
