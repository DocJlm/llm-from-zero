from pathlib import Path
import datetime,hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='fabce9d09b060c9f937a7eca3fd40f0b322f618f'
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
            'labs/156-reservation-translation/README.md','labs/156-reservation-translation/FUSION_GUIDE.md']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
shutil.copyfile(R/'research/reservation-translation-fusion-v1/run-command.py',D/'run-command.py')
cache=R/'.references/reservation-translation-ptq-v1';cache.mkdir(parents=True,exist_ok=False);sources=[]
for name,url in [('numpy-rint.html','https://numpy.org/doc/2.3/reference/generated/numpy.rint.html'),('numpy-frombuffer.html','https://numpy.org/doc/2.3/reference/generated/numpy.frombuffer.html'),
                 ('windows-process-memory.html','https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-getprocessmemoryinfo'),('windows-memory-counters.html','https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex')]:
    data=urllib.request.urlopen(url,timeout=30).read();p=cache/name;p.write_bytes(data)
    sources.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_at_acquisition':'not_read'})
(D/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
(D/'start.json').write_text(json.dumps({'parent_commit':parent,'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active',
 'scope':'actual int4/int8 packs, training-only calibration, independent readback and F/PTQ queue','runtime':'Python3.13.7 NumPy2.3.5 Torch2.9.1+cpu','psutil':'not installed; no installation; use documented OS memory counters'},indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'sources':len(sources),'parent':parent}))
