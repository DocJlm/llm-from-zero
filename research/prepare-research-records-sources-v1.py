from pathlib import Path
from html.parser import HTMLParser
import datetime,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/research-records-v1';OUT.mkdir(parents=True,exist_ok=False)
class Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ['script','style']:self.skip+=1
        if tag in ['p','div','li','h1','h2','h3','h4','tr','section']:self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ['script','style']:self.skip-=1
        if tag in ['p','div','li','h1','h2','h3','h4','tr','section']:self.parts.append('\n')
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
records=[]
for name,url in [
    ('neurips-checklist','https://neurips.cc/public/guides/PaperChecklist'),
    ('prov-overview','https://www.w3.org/TR/2013/NOTE-prov-overview-20130430/'),
    ('acm-artifacts','https://www.acm.org/publications/policies/artifact-review-and-badging-current')]:
    row={'name':name,'url':url,'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'LLM-from-zero source archiving'}),timeout=35) as response:
            b=response.read();row.update(status=response.status,final_url=response.url)
        path=OUT/(name+'.html');path.write_bytes(b)
        parser=Text();parser.feed(b.decode('utf-8'))
        text='\n'.join(' '.join(line.split()) for line in ''.join(parser.parts).splitlines() if line.strip())+'\n'
        txt=OUT/(name+'.txt');txt.write_text(text,encoding='utf-8')
        row.update(html=ident(path),text=ident(txt),state='acquired_not_automatically_read')
    except Exception as e:row.update(state='acquisition_failed',error=type(e).__name__+': '+str(e))
    records.append(row)
target=ROOT/'research/manifests/research-records-sources-v1.json'
with target.open('x',encoding='utf-8') as f:json.dump(records,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(records,ensure_ascii=False,indent=2))
