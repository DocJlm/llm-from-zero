from pathlib import Path
import base64,json,hashlib,struct,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;output=D/'browser-v1';output.mkdir(exist_ok=True);batch=sys.argv[1];rows=json.loads((D/('screenshot-batch-'+batch+'.json')).read_text(encoding='utf8'));records=[]
for row in rows:
 name=row['name'];assert name.replace('-','').isalnum() and row['mimeType']=='image/png'
 source=R/'tmp/maxproof-formal-screenshots'/(name+'.b64');data=base64.b64decode(source.read_text(encoding='ascii'));assert data[:8]==b'\x89PNG\r\n\x1a\n';dest=output/(name+'.png')
 with dest.open('xb') as f:f.write(data)
 width,height=struct.unpack('>II',data[16:24]);records.append({**row,'path':dest.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'width':width,'height':height,'pixels_modified':False})
with (D/('screenshots-'+batch+'.json')).open('x',encoding='utf8',newline='\n') as f:json.dump(records,f,indent=2);f.write('\n')
print({'saved':len(records),'batch':batch})
