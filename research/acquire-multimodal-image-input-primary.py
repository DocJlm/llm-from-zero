"""Archive adopted official image I/O sources; acquisition is not reading."""
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT=Path('.references/multimodal-image-input/primary-v1')
MANIFEST=Path('research/manifests/multimodal-image-input-primary-v1.json')
SOURCES=[
 ('pillow-concepts','https://pillow.readthedocs.io/en/stable/handbook/concepts.html'),
 ('pillow-image','https://pillow.readthedocs.io/en/stable/reference/Image.html'),
 ('pillow-imageops','https://pillow.readthedocs.io/en/stable/reference/ImageOps.html'),
 ('pillow-file-handling','https://pillow.readthedocs.io/en/stable/reference/open_files.html'),
 ('pillow-pypi-12.3.0','https://pypi.org/pypi/pillow/12.3.0/json'),
]
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
BLOCK={'p','div','section','article','main','h1','h2','h3','h4','h5','h6','li','ul','ol','pre','blockquote','table','tr','dt','dd'}


class Extract(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.depth=0;self.skip=0;self.parts=[];self.matches=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if not self.depth:
   if tag!='article' or a.get('id')!='furo-main-content':return
   self.depth=1;self.matches+=1
  elif tag not in VOID:self.depth+=1
  if self.skip or tag in {'script','style','nav','footer','button'}:
   if tag not in VOID:self.skip+=1
   return
  if tag in BLOCK or tag in {'br','hr'}:self.parts.append('\n')
  if tag in {'td','th'}:self.parts.append(' | ')
  if tag=='img':self.parts.append('[IMAGE: '+a.get('alt','')+']\n')
 def handle_endtag(self,tag):
  if not self.depth:return
  if self.skip:self.skip-=1
  elif tag in BLOCK:self.parts.append('\n')
  if tag not in VOID:self.depth-=1
 def handle_data(self,data):
  if self.depth and not self.skip:self.parts.append(data)


def identity(p):
 b=p.read_bytes();return {'path':p.as_posix(),'bytes':len(b),'sha256':sha256(b).hexdigest()}


def main():
 assert not MANIFEST.exists()
 ROOT.mkdir(parents=True,exist_ok=False)
 record={'date':'2026-10-06','status':'acquisition_only_not_read','versioned_web_tool_failure':'12.3.0 path for Concepts/Image/ImageOps not accessible via web tool; stable snapshots retain actual observed title/version','sources':[]}
 for key,url in SOURCES:
  row={'id':key,'requested_url':url,'requested_utc':datetime.now(timezone.utc).isoformat(),'reading_status':'not_read'}
  try:
   with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-source-research/1.0'}),timeout=30) as response:
    raw=response.read();row.update(final_url=response.url,http_status=response.status,content_type=response.headers.get('Content-Type'))
   p=ROOT/(key+('.json' if url.endswith('/json') else '.html'));p.write_bytes(raw);row['original']=identity(p)
   if p.suffix=='.html':
    source=raw.decode('utf-8');title=re.search(r'<title>(.*?)</title>',source,re.S);row['title']=title[1].strip() if title else None
    assert '12.3.0' in (row['title'] or ''),'Observed documentation version changed'
    extractor=Extract();extractor.feed(source)
    assert extractor.matches==1 and extractor.depth==0,(extractor.matches,extractor.depth)
    text='\n'.join(s.rstrip() for s in ''.join(extractor.parts).splitlines())
    text=re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',text).strip()+'\n'
    target=p.with_suffix('.txt');target.write_text(text,encoding='utf-8',newline='\n')
    row['extracted']=dict(**identity(target),lines=len(text.splitlines()))
   else:
    metadata=json.loads(raw);assert metadata['info']['version']=='12.3.0'
    row['release_metadata']={k:metadata['info'].get(k) for k in ['name','version','requires_python','license_expression']}
    row['selected_archives']=[{k:e.get(k) for k in ['filename','url','size','digests','python_version','packagetype']} for e in metadata['urls'] if e['packagetype']=='sdist' or e['filename'].endswith('cp313-cp313-win_amd64.whl')]
  except Exception as exc:row['error']=str(exc)
  record['sources'].append(row)
  MANIFEST.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
  print(json.dumps({k:row[k] for k in ['id','title','extracted','release_metadata','error'] if k in row},ensure_ascii=False),flush=True)
 assert all('error' not in row for row in record['sources'])


if __name__=='__main__':main()
