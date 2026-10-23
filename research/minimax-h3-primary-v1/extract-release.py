from pathlib import Path
from html.parser import HTMLParser
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-h3-primary-v1'
class Body(HTMLParser):
 def __init__(self,root):super().__init__(convert_charrefs=True);self.root=root;self.active=0;self.skip=[];self.parts=[];self.media=[];self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag==self.root:self.active+=1
  if not self.active:return
  if tag in ['script','style','nav','header','footer']:self.skip.append(tag)
  if self.skip:return
  if tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','br','pre']:self.parts.append('\n')
  if tag in ['img','video','audio','source','iframe']:self.media.append({'tag':tag,**{k:a[k] for k in ['src','alt','srcset','poster','type'] if a.get(k)}})
  if tag in ['td','th']:self.parts.append(' | ')
  if tag=='a' and a.get('href'):self.links.append(a['href'])
 def handle_endtag(self,tag):
  if self.skip and self.skip[-1]==tag:self.skip.pop()
  if self.active and tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','pre']:self.parts.append('\n')
  if tag==self.root:self.active-=1
 def handle_data(self,data):
  if self.active and not self.skip:self.parts.append(data)
rows=[]
for name in ['h3','music3','speech28','maxproof']:
 p=C/name/'release.html';s=p.read_text(encoding='utf8');root='article' if '<article' in s else 'main';body=Body(root);body.feed(s);lines=[x.strip() for x in ''.join(body.parts).splitlines() if x.strip()];out=C/name/'release-body.txt';assert not out.exists();out.write_text('\n'.join(lines)+'\n',encoding='utf8')
 rows.append({'model':name,'root':root,'html_path':p.relative_to(R).as_posix(),'html_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'text_path':out.relative_to(R).as_posix(),'text_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'lines':len(lines),'media':body.media,'links':body.links,'state':'extracted_not_read'})
(D/'release-extraction.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps([{'model':x['model'],'lines':x['lines'],'media_tags':len(x['media']),'links':len(x['links'])} for x in rows]))
