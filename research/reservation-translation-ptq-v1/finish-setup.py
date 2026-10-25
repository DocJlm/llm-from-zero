from pathlib import Path
import datetime,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;cache=R/'.references/reservation-translation-ptq-v1'
assert not list(cache.iterdir())
(D/'acquisition-failure.json').write_text(json.dumps({'url':'https://numpy.org/doc/2.3/reference/generated/numpy.rint.html','result':'HTTP403 in direct cache request; web reader succeeded','action':'use published official repository source, no retry of rejected URL'},indent=2)+'\n',encoding='utf8',newline='\n')
revision=json.load(urllib.request.urlopen('https://api.github.com/repos/MicrosoftDocs/sdk-api/commits/docs',timeout=30))['sha']
urls=[('numpy-ufunc-docstrings.py','https://raw.githubusercontent.com/numpy/numpy/v2.3.5/numpy/_core/code_generators/ufunc_docstrings.py'),
      ('numpy-add-newdocs.py','https://raw.githubusercontent.com/numpy/numpy/v2.3.5/numpy/_core/_add_newdocs.py'),
      ('windows-process-memory.md',f'https://raw.githubusercontent.com/MicrosoftDocs/sdk-api/{revision}/sdk-api-src/content/psapi/nf-psapi-getprocessmemoryinfo.md'),
      ('windows-memory-counters.md',f'https://raw.githubusercontent.com/MicrosoftDocs/sdk-api/{revision}/sdk-api-src/content/psapi/ns-psapi-process_memory_counters_ex.md')]
sources=[]
for name,url in urls:
    data=urllib.request.urlopen(url,timeout=30).read();p=cache/name;p.write_bytes(data)
    sources.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_at_acquisition':'not_read'})
(D/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
(D/'start.json').write_text(json.dumps({'parent_commit':'fabce9d09b060c9f937a7eca3fd40f0b322f618f','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal':'active',
 'scope':'actual int4/int8 packs, training-only calibration, independent readback and F/PTQ queue','runtime':'Python3.13.7 NumPy2.3.5 Torch2.9.1+cpu','psutil':'absent; no installation; native process memory counters','microsoft_revision':revision},indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'sources':len(sources),'microsoft_revision':revision}))
