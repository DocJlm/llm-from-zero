from pathlib import Path
from html.parser import HTMLParser
import re,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
class Text(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag in ['script','style','svg']:self.skip+=1
  if not self.skip and tag in ['div','p','tr','li','h1','h2','h3','h4','br','article','section']:self.parts.append('\n')
  if not self.skip and tag in ['td','th']:self.parts.append(' | ')
 def handle_endtag(self,tag):
  if tag in ['script','style','svg'] and self.skip:self.skip-=1
  if not self.skip and tag in ['p','tr','li','h1','h2','h3','h4','div']:self.parts.append('\n')
 def handle_data(self,s):
  if not self.skip:self.parts.append(s)
rows=[]
for p in (C/'official').glob('*.decoded.html'):
 parser=Text();parser.feed(p.read_text(encoding='utf8'));s='\n'.join(x.strip() for x in ''.join(parser.parts).splitlines() if x.strip());out=p.with_suffix('.txt');assert not out.exists();out.write_text(s+'\n',encoding='utf8');rows.append({'path':out.relative_to(R).as_posix(),'lines':len(s.splitlines()),'characters':len(s),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'reading':'extracted_not_read'})
(D/'web-text-index.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(rows)
