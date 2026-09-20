"""Fixed primary-source intake only. Acquisition does not imply reading."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen
from pypdf import PdfReader
from html.parser import HTMLParser

class ReadableText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip=0
        self.lines=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript'): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript') and self.skip: self.skip-=1
    def handle_data(self,data):
        if not self.skip and data.strip():self.lines.append(data.strip())

ROOT=Path(__file__).resolve().parents[1]
SOURCES=[
    ('olmo-1-v4','https://arxiv.org/pdf/2402.00838v4','pdf'),
    ('olmo-2-v3','https://arxiv.org/pdf/2501.00656v3','pdf'),
    ('olmo-3-v2','https://arxiv.org/pdf/2512.13961v2','pdf'),
    ('official-olmo-index','https://allenai.org/olmo','html'),
    ('official-language-models','https://allenai.org/language-models','html'),
]

def acquire(item):
    name,url,kind=item
    folder=ROOT/'.references/olmo-family'/name
    folder.mkdir(parents=True,exist_ok=False)
    request=Request(url,headers={'User-Agent':'llm-from-zero research source snapshot'})
    with urlopen(request,timeout=90) as response:
        data=response.read()
        final_url=response.url
    source=folder/f'source.{kind}'
    with source.open('xb') as f:f.write(data)
    record={'id':name,'url':url,'final_url':final_url,'path':str(source.relative_to(ROOT)),
            'bytes':len(data),'sha256':sha256(data).hexdigest(),
            'acquired_utc':datetime.now(timezone.utc).isoformat(),'reading_status':'acquired_not_read'}
    if kind=='pdf':
        assert data.startswith(b'%PDF'),name
        reader=PdfReader(io.BytesIO(data))
        record['pages']=len(reader.pages)
        record['page_texts']=[]
        for number,page in enumerate(reader.pages,1):
            text=page.extract_text() or ''
            path=folder/f'page-{number:03d}.txt'
            with path.open('x',encoding='utf-8') as f:f.write(text)
            record['page_texts'].append({'page':number,'path':str(path.relative_to(ROOT)),
                                          'characters':len(text),'sha256':sha256(path.read_bytes()).hexdigest()})
    else:
        parser=ReadableText()
        parser.feed(data.decode('utf-8'))
        text='\n'.join(parser.lines)
        path=folder/'text.txt'
        with path.open('x',encoding='utf-8') as f:f.write(text)
        record['text_path']=str(path.relative_to(ROOT))
        record['text_sha256']=sha256(path.read_bytes()).hexdigest()
    with (folder/'acquisition.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
    print(name,len(data),record.get('pages','html'),flush=True)
    return record

with ThreadPoolExecutor(max_workers=3) as pool:
    records=list(pool.map(acquire,SOURCES))
result={'scope':'Fixed raw snapshots and extracted text only; track actual reading separately. Images/video/link targets not automatically read.',
        'sources':records}
with (ROOT/'research/manifests/olmo-family-primary.json').open('x',encoding='utf-8') as f:
    json.dump(result,f,ensure_ascii=False,indent=2)
print('Acquired',len(records),'sources; none marked fully read.')
