from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[1];D=R/'research/cispo-lab-v1';L=R/'labs/137-cispo-weights';assert not D.exists() and not L.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='33886d991d9639bfa68ea758e5fd53c5c05cb70f'
D.mkdir();L.mkdir()
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Lab137 portable arithmetic, deterministic data/reward contracts, optional tiny-model loss/gradient/restore diagnostics and full training design; formal integration follows','formal_content_before':297,'navigation_before':7,'new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
source=R/'research/minimax-m1-primary-v1'
for name in ['training-design.json']:(L/name).write_bytes((source/name).read_bytes())
s=(source/'check-cispo.py').read_text(encoding='utf8').replace('import hashlib,itertools,json,math,sys,time','import argparse,hashlib,itertools,json,math,sys,time')
s=s.replace("D=Path(__file__).resolve().parent;out=D/'arithmetic-v1';assert not out.exists();started=time.perf_counter()","ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out)\nif out.exists():raise SystemExit('output already exists; no overwrite')\nstarted=time.perf_counter()")
s=s.replace("out.mkdir();data=", "out.mkdir(parents=True);data=").replace("'command':'python -B -X utf8 research/minimax-m1-primary-v1/check-cispo.py'","'command':['python','-B','-X','utf8','run.py','--out',str(out)]")
(L/'run.py').write_text(s,encoding='utf8')
s=(source/'check-design.py').read_text(encoding='utf8').replace('import hashlib,json','import argparse,hashlib,json,sys\nif sys.flags.optimize:raise SystemExit(\'Run without -O\')\nap=argparse.ArgumentParser();ap.add_argument(\'--out\',required=True);args=ap.parse_args();outdir=Path(args.out)\nif outdir.exists():raise SystemExit(\'output already exists; no overwrite\')')
s=s.replace("out=D/'design-budget.json';assert not out.exists();out.write_text", "outdir.mkdir(parents=True);out=outdir/'resource-estimates.json';out.write_text")
(L/'resource-budget.py').write_text(s,encoding='utf8')
print('prepared Lab137 and preserved original research evidence')
