"""Archive selected official Gemma 4 sources; acquisition is not reading."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import runpy
from html.parser import HTMLParser


class ArticleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth=0
        self.skip=False
        self.parts=[]
        self.found=False

    def handle_starttag(self,tag,attrs):
        if tag=='div' and 'devsite-article-body' in dict(attrs).get('class','').split():
            self.depth=1
            self.found=True
        elif self.depth and tag=='div':
            self.depth+=1
        if self.depth and tag in ['script','style']:
            self.skip=True

    def handle_endtag(self,tag):
        if self.depth and tag=='div':
            self.depth-=1
        if tag in ['script','style']:
            self.skip=False

    def handle_data(self,data):
        if self.depth and not self.skip and data.strip():
            self.parts.append(data.strip())

ROOT=Path(__file__).resolve().parents[1]
helpers=runpy.run_path(str(ROOT/'research/acquire-kimi-primary.py'))
fetch,pdf_pages=helpers['fetch'],helpers['pdf_pages']
destination=ROOT/'.references/google-primary/gemma-4/arxiv-2607.02770v2'
sources={
    'report.pdf':'https://arxiv.org/pdf/2607.02770v2',
    'version.html':'https://arxiv.org/abs/2607.02770v2',
    'model-card.html':'https://ai.google.dev/gemma/docs/core/model_card_4',
    'releases.html':'https://ai.google.dev/gemma/docs/releases',
}
records=[]
for name,url in sources.items():
    path=destination/name
    data=fetch(url,path)
    record={'url':url,'cache':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),
            'bytes':len(data),'state':'acquired_not_read'}
    if name.endswith('.pdf'):
        assert data.startswith(b'%PDF-')
        record['pages']=pdf_pages(path)
    elif name in ['model-card.html','releases.html']:
        article=ArticleText()
        article.feed(data.decode('utf-8'))
        assert article.found and article.depth==0
        text='\n'.join(article.parts)
        path.with_suffix('.txt').write_text(text+'\n',encoding='utf-8')
        record['extracted_characters']=len(text)
    records.append(record)
manifest=ROOT/'research/manifests/gemma4-primary.json'
payload={'acquired_at':datetime.now(timezone.utc).isoformat(),'files':records,
         'scope':'Fixed report version and dated webpage snapshots; no weights, model execution or implied full reading.'}
manifest.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(payload,ensure_ascii=False))
