"""Fix the adopted NumPy/PNG API pages and package metadata; acquisition is not reading."""
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT=Path('.references/multimodal-image-input/array-png-v1')
MANIFEST=Path('research/manifests/multimodal-image-input-array-png-v1.json')
assert not ROOT.exists() and not MANIFEST.exists()
ROOT.mkdir(parents=True)
urls={
 'numpy-asarray':'https://numpy.org/doc/2.3/reference/generated/numpy.asarray.html',
 'numpy-transpose':'https://numpy.org/doc/2.3/reference/generated/numpy.transpose.html',
 'numpy-ascontiguousarray':'https://numpy.org/doc/2.3/reference/generated/numpy.ascontiguousarray.html',
 'numpy-astype':'https://numpy.org/doc/2.3/reference/generated/numpy.ndarray.astype.html',
 'pillow-image-file-formats':'https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html',
 'numpy-pypi-2.3.5':'https://pypi.org/pypi/numpy/2.3.5/json',
}
class Article(HTMLParser):
 def __init__(self): super().__init__(convert_charrefs=True);self.depth=0;self.parts=[];self.count=0;self.skip=0
 def handle_starttag(self,tag,attrs):
  if not self.depth:
   if tag!='article':return
   self.depth=1;self.count+=1
  elif tag not in {'br','hr','img','input','meta','link','wbr','source','area','base','col','embed','param','track'}:self.depth+=1
  if self.skip or tag in {'script','style','nav','footer','button'}:
   if tag not in {'br','hr','img','input','meta','link'}:self.skip+=1
   return
  if tag in {'p','div','section','h1','h2','h3','h4','li','ul','ol','pre','blockquote','table','tr','dt','dd','br','hr'}:self.parts.append('\n')
  if tag in {'td','th'}:self.parts.append(' | ')
  if tag=='img':self.parts.append('[IMAGE: '+dict(attrs).get('alt','')+']')
 def handle_endtag(self,tag):
  if not self.depth:return
  if self.skip:self.skip-=1
  elif tag in {'p','div','section','h1','h2','h3','h4','li','ul','ol','pre','blockquote','table','tr','dt','dd'}:self.parts.append('\n')
  if tag not in {'br','hr','img','input','meta','link','wbr','source','area','base','col','embed','param','track'}:self.depth-=1
 def handle_data(self,text):
  if self.depth and not self.skip:self.parts.append(text)
def identity(p):
 b=p.read_bytes();return dict(path=p.as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
record={'date':datetime.now(timezone.utc).isoformat(),'status':'acquired_not_read','sources':[]}
for name,url in urls.items():
 with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-source-research/1.0'}),timeout=30) as r:
  raw=r.read();row=dict(id=name,url=url,final_url=r.url,http_status=r.status)
 path=ROOT/(name+('.json' if url.endswith('/json') else '.html'));path.write_bytes(raw);row['original']=identity(path)
 if path.suffix=='.html':
  text=raw.decode('utf-8');row['title']=re.search(r'<title>(.*?)</title>',text,re.S)[1]
  assert ('12.3.0' if name.startswith('pillow') else '2.3') in row['title']
  parser=Article();parser.feed(text);assert parser.count==1 and parser.depth==0
  plain='\n'.join(s.rstrip() for s in ''.join(parser.parts).splitlines())
  plain=re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',plain).strip()+'\n'
  target=path.with_suffix('.txt');target.write_text(plain,encoding='utf-8',newline='\n')
  row['extracted']={**identity(target),'lines':len(plain.splitlines())}
 else:
  meta=json.loads(raw);assert meta['info']['version']=='2.3.5'
  row['selected_wheel']=next({k:x[k] for k in ['filename','url','size','digests']} for x in meta['urls'] if x['filename'].endswith('cp313-cp313-win_amd64.whl'))
 record['sources'].append(row);MANIFEST.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({k:row[k] for k in ['id','title','extracted','selected_wheel'] if k in row},ensure_ascii=False),flush=True)
