from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-speech-primary-v1'
pdf=C/'paper/paper-v1.pdf';assert pdf.read_bytes().startswith(b'%PDF')
raw=(C/'paper/layout-utf8.txt').read_bytes();s=raw.decode('utf8','surrogatepass');parts=[];pairs=0;unmapped=[];i=0
while i<len(s):
 code=ord(s[i])
 if 0xd800<=code<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:parts.append(chr(0x10000+(code-0xd800)*1024+ord(s[i+1])-0xdc00));pairs+=1;i+=2;continue
 if 0xd800<=code<=0xdfff:unmapped.append({'index':i,'codepoint':hex(code)});parts.append('[UNMAPPED_'+hex(code)+']')
 else:parts.append(s[i])
 i+=1
text=''.join(parts);txt=C/'paper/layout-normalized.txt';assert not txt.exists();txt.write_bytes(text.encode())
normalization={'raw_path':'.references/minimax-speech-primary-v1/paper/layout-utf8.txt','raw_sha256':hashlib.sha256(raw).hexdigest(),'joined_surrogate_pairs':pairs,'unmapped':unmapped,'replacement_chars':text.count('\ufffd'),'normalized_sha256':hashlib.sha256(text.encode()).hexdigest()}
(D/'text-normalization.json').write_text(json.dumps(normalization,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert not unmapped and not text.count('\ufffd')
pages=text.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages;records=[]
for i,text in enumerate(pages,1):
 p=C/'paper/pages'/f'{i:02}.txt';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf8');records.append({'page':i,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':len(text.splitlines()),'state':'extracted_not_read'})
class Body(HTMLParser):
 def __init__(self,root,base):super().__init__(convert_charrefs=True);self.root=root;self.base=base;self.active=0;self.skip=[];self.parts=[];self.media=[];self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag==self.root:self.active+=1
  if not self.active:return
  if tag in ['script','style','nav','header','footer']:self.skip.append(tag)
  if self.skip:return
  if tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','br','pre']:self.parts.append('\n')
  if tag in ['td','th']:self.parts.append(' | ')
  if tag in ['img','video','audio','source','iframe']:self.media.append({'tag':tag,**{k:urljoin(self.base,a[k]) if k=='src' else a[k] for k in ['src','alt','type'] if a.get(k)}})
  if tag=='a' and a.get('href'):self.links.append(urljoin(self.base,a['href']))
 def handle_endtag(self,tag):
  if self.skip and self.skip[-1]==tag:self.skip.pop()
  if self.active and tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','pre']:self.parts.append('\n')
  if tag==self.root:self.active-=1
 def handle_data(self,data):
  if self.active and not self.skip:self.parts.append(data)
html=[]
for name,base in [('demo','https://minimax-ai.github.io/tts_tech_report/'),('speech26','https://www.minimax.io/news/minimax-speech-26'),('speech28','https://www.minimax.io/news/minimax-speech-28'),('docs','https://platform.minimax.io/docs/api-reference/speech-t2a-intro')]:
 p=C/name/({'demo':'index.html','docs':'speech-intro.html'}.get(name,'release.html'));s=p.read_text(encoding='utf8');root='article' if '<article' in s else 'main' if '<main' in s else 'body';b=Body(root,base);b.feed(s);text='\n'.join(x.strip() for x in ''.join(b.parts).splitlines() if x.strip())+'\n';out=p.with_name('body.txt');assert not out.exists();out.write_text(text,encoding='utf8');html.append({'name':name,'root':root,'path':out.relative_to(R).as_posix(),'lines':len(text.splitlines()),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'media':b.media,'links':b.links,'state':'extracted_not_read'})
(D/'extraction.json').write_text(json.dumps({'paper':records,'html':html},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'paper_pages':len(pages),'html':[{'name':x['name'],'lines':x['lines'],'media':len(x['media'])} for x in html]}))
