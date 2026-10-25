from pathlib import Path
import datetime,hashlib,json,shutil,subprocess,urllib.request

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='331c5e76e21ff91ff1d4347b2244ee729b4c90a6'
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/156-reservation-translation/README.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
shutil.copyfile(R/'research/reservation-translation-data-v1/run-command.py',D/'run-command.py')
sources=[];cache=R/'.references/reservation-translation-core-v1';cache.mkdir(parents=True,exist_ok=False)
for name,remote in [('transformer.py','torch/nn/modules/transformer.py'),('serialization.rst','docs/source/notes/serialization.rst'),('randomness.rst','docs/source/notes/randomness.rst')]:
    url='https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/'+remote
    data=urllib.request.urlopen(url,timeout=30).read();(cache/name).write_bytes(data)
    sources.append({'path':(cache/name).relative_to(R).as_posix(),'url':url,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_at_acquisition':'not_read'})
(D/'sources.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf8',newline='\n')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active','scope':'original Lab156 neural training and deterministic recovery'},indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'sources':len(sources),'parent':parent}))
