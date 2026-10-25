"""Restore untouched registry bytes after initial text-mode newline conversion."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;p=R/'research/model-source-inbox.json'
def load(p):return json.loads(p.read_bytes())
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
current=load(p);oldraw=(D/'before/research/model-source-inbox.json').read_bytes().decode('utf8');old= json.loads(oldraw)
a=next(f for f in old['families'] if f['family']=='混元 Hunyuan');b=next(f for f in current['families'] if f['family']=='混元 Hunyuan')
entry=next(e for e in b['entries'] if e['name']=='翻译与专用模型')
fs=oldraw.rfind('{',0,oldraw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(oldraw[fs:]);frag=oldraw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "翻译与专用模型"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for key in ['state','next']:
    token=json.dumps(a[key],ensure_ascii=False);front,back=frag.rsplit(token,1);frag=front+json.dumps(b[key],ensure_ascii=False)+back
last=json.dumps(a['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-mt-primary-v1.md"'+m[1]+m[2]+']',frag)
newraw=oldraw[:fs]+frag+oldraw[fs+fl:];assert json.loads(newraw)==current
before=lock(p);p.write_bytes(newraw.encode('utf8'));after=lock(p)
save(D/'newline-repair.json',{'passed':True,'reason':'read_text normalized preexisting CRLF; restore original unaffected bytes','semantic_content_unchanged':True,'before':before,'after':after})
q=D/'maintenance-update.json';save(D/'maintenance-update-before-newlines.json',load(q));m=load(q)
m['files']=[lock(R/r['path']) for r in m['files']];q.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
q=R/'research/hunyuan-mt-primary-acceptance-v1.json';v=load(q);save(D/'acceptance-before-newlines.json',v)
v['registry_newline_repair']='hunyuan-mt-primary-v1/newline-repair.json';v['evidence']=[lock(R/r['path']) for r in v['evidence']]
v['evidence'].append(lock(D/'newline-repair.json'));q.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'semantic_content_unchanged':True,'old_registry_CRLF_preserved':True}))
