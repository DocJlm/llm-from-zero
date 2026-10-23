from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse,parse_qs
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/maxproof-primary-v1'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
pdf=C/'paper/paper-v1.pdf';assert pdf.read_bytes().startswith(b'%PDF');rawpath=pdf.with_name('layout-utf8.txt');assert rawpath.exists()
raw=rawpath.read_bytes();s=raw.decode('utf8','surrogatepass');out=[];i=0;pairs=0;unmapped=[]
while i<len(s):
 code=ord(s[i])
 if 0xd800<=code<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:out.append(chr(0x10000+(code-0xd800)*1024+ord(s[i+1])-0xdc00));pairs+=1;i+=2;continue
 if 0xd800<=code<=0xdfff:
  unmapped.append({'index':i,'page':s[:i].count('\f')+1,'codepoint':hex(code),'context':ascii(s[max(0,i-35):i+36])});out.append('[UNMAPPED_'+hex(code)+']')
 else:out.append(s[i])
 i+=1
s=''.join(out);assert '\ufffd' not in s
normalized=pdf.with_name('layout-normalized.txt');normalized.write_text(s,encoding='utf8')
pages=s.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages;records=[]
for i,s in enumerate(pages,1):
 p=C/'paper/pages'/f'{i:02}.txt';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8');records.append({'page':i,**rec(p),'lines':len(s.splitlines()),'state':'extracted_not_read'})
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
  if tag in ['img','video','audio','source','iframe']:
   src=urljoin(self.base,a.get('src',''));q=parse_qs(urlparse(src).query)
   if urlparse(src).path=='/_next/image' and q.get('url'):src=urljoin(self.base,q['url'][0])
   self.media.append({'tag':tag,'src':src,'alt':a.get('alt','')})
  if tag=='a' and a.get('href'):self.links.append(urljoin(self.base,a['href']))
 def handle_endtag(self,tag):
  if self.skip and self.skip[-1]==tag:self.skip.pop()
  if self.active and tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','pre']:self.parts.append('\n')
  if tag==self.root:self.active-=1
 def handle_data(self,data):
  if self.active and not self.skip:self.parts.append(data)
p=C/'blog/release.html';html=p.read_text(encoding='utf8');root='article' if '<article' in html else 'main';b=Body(root,'https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution');b.feed(html)
s='\n'.join(x.strip() for x in ''.join(b.parts).splitlines() if x.strip())+'\n';body=p.with_name('body.txt');body.write_text(s,encoding='utf8');old=R/'.references/minimax-h3-primary-v1/maxproof/release-body.txt'
report={'paper':records,'normalization':{'raw':rec(rawpath),'normalized':rec(normalized),'joined_surrogate_pairs':pairs,'unmapped':unmapped,'unmapped_policy':'Explicit markers retained; inspect original PDF pages8,16,50 and HTML formula source before adopting those expressions.'},'blog':{**rec(body),'lines':len(s.splitlines()),'root':root,'media':b.media,'links':b.links,'state':'extracted_not_read','previous_body':rec(old),'same_as_previous_body':old.read_bytes()==body.read_bytes()}}
(D/'extraction.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'paper_pages':len(pages),'blog_lines':len(s.splitlines()),'blog_media':b.media,'links':b.links,'same_as_previous_body':report['blog']['same_as_previous_body']},ensure_ascii=False))
