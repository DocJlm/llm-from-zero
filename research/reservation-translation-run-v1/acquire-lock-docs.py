from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;cache=R/'.references/reservation-translation-run-v1';cache.mkdir(parents=True,exist_ok=False)
rows=[]
for name in ['msvcrt.rst','fcntl.rst']:
    url='https://raw.githubusercontent.com/python/cpython/v3.13.7/Doc/library/'+name
    data=urllib.request.urlopen(url,timeout=30).read();p=cache/name;p.write_bytes(data)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_at_acquisition':'not_read'})
(D/'sources.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'files':len(rows)}))
