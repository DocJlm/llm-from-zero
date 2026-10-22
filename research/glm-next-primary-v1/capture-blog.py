"""Record browser-rendered public article text; raw retrieval is not reading credit."""
from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;name=sys.argv[1]
c=R/'.references/glm-next-primary-v1/blogs'
p=subprocess.run(['cmd','/c','npx','--no-install','--package','@playwright/cli','playwright-cli','-s=glmnextresearch','run-code','--filename',str(D/'browser-capture-blog.js')],cwd=R,capture_output=True);assert p.returncode==0,p.stdout
raw=(p.stdout+p.stderr).decode('utf-8');assert '### Error' not in raw
(c/(name+'.browser-capture.log')).write_bytes(p.stdout+p.stderr)
j=json.JSONDecoder().raw_decode(raw.split('### Result',1)[1].lstrip())[0]
assert j['url']=='https://z.ai/blog/'+name
textpath=c/(name+'.rendered.txt');metapath=c/(name+'.dom.json')
textpath.write_bytes(j['text'].encode());metapath.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
mfile=R/'research/manifests/glm-next-primary-v1.json';m=json.loads(mfile.read_bytes())
for path in [textpath,metapath]:m.setdefault('browser_captures',[]).append({'path':path.relative_to(R).as_posix(),'url':j['url'],'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'state_when_captured':'not_read'})
mfile.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'title':j['title'],'text_lines':len(j['text'].splitlines()),'text_chars':len(j['text']),'images':len(j['images']),'headings':j['headings']},ensure_ascii=False))
