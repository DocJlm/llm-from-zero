"""Extract adopted HTML containers for source reading; this does not mark them read."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
import json
import re
import hashlib

VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
BLOCK={'p','div','section','article','main','h1','h2','h3','h4','h5','h6','li','ul','ol','pre','blockquote','table','tr'}

class Extract(HTMLParser):
    def __init__(self,key,url):
        super().__init__(convert_charrefs=True)
        self.key=key;self.url=url;self.depth=0;self.skip=0;self.parts=[];self.images=[];self.links=[];self.matches=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        target=(self.key=='sre-troubleshooting' and tag=='div' and a.get('id')=='content'
                or self.key in {'otel-traces','otel-trace-api'} and tag=='main'
                or self.key=='pypa-pyproject' and tag=='article' and a.get('id')=='furo-main-content')
        if not self.depth:
            if not target:return
            self.depth=1;self.matches+=1
        elif tag not in VOID:self.depth+=1
        if tag in {'script','style','nav','footer'} or self.skip:
            if tag not in VOID:self.skip+=1
            return
        if tag in BLOCK or tag in {'br','hr'}:self.parts.append('\n')
        if tag=='img':
            src=a.get('src')
            if src:self.images.append({'url':urljoin(self.url,src),'alt':a.get('alt','')})
            self.parts.append('[IMAGE: '+a.get('alt','')+']\n')
        if tag=='a' and a.get('href'):self.links.append(urljoin(self.url,a['href']))
        if tag in {'td','th'}:self.parts.append(' | ')
    def handle_endtag(self,tag):
        if not self.depth:return
        if self.skip:
            self.skip-=1
        elif tag in BLOCK:self.parts.append('\n')
        if tag not in VOID:self.depth-=1
    def handle_data(self,data):
        if self.depth and not self.skip:self.parts.append(data)

manifest=Path('research/manifests/application-delivery-primary-acquisition.json')
data=json.loads(manifest.read_bytes())
for row in data['sources']:
    parser=Extract(row['id'],row['url'])
    parser.feed(Path(row['path']).read_text(encoding='utf-8'))
    assert parser.matches==1 and parser.depth==0,(row['id'],parser.matches,parser.depth)
    text='\n'.join(line.rstrip() for line in ''.join(parser.parts).splitlines())
    text=re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',text).strip()+'\n'
    p=Path(row['path']).with_suffix('.txt');b=text.encode()
    assert not p.exists();p.write_bytes(b)
    row['extracted_text']={'path':p.as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'lines':len(text.splitlines())}
    row['body_images']=parser.images;row['body_links']=list(dict.fromkeys(parser.links))
    print(json.dumps({'id':row['id'],'text':row['extracted_text'],'images':parser.images},ensure_ascii=False))
manifest.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
