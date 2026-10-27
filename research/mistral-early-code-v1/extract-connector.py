from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references/mistral-early-code-v1'
rows=json.loads((S/'discovery/source-responses.json').read_bytes())
manifest=[]
for row in rows:
    x=row['result']['structuredContent'];assert x['encoding']=='utf-8'
    b=x['content'].encode('utf8')
    digest=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert digest==row['blob_sha']==x['sha'],(row['path'],digest,x['sha'])
    p=S/row['label']/row['path'];p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)
    manifest.append({'label':row['label'],'commit':row['commit'],'repository_path':row['path'],'blob_sha':digest,
        'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
        'lines':len(b.decode('utf8').splitlines()),'state_at_acquisition':'unread'})
with (D/'acquired-code.json').open('x',encoding='utf8',newline='\n') as f:json.dump(manifest,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'physical_files':len(manifest),'distinct_contents':len({x['sha256'] for x in manifest}),'physical_lines':sum(x['lines'] for x in manifest)}))
