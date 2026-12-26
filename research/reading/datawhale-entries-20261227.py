"""Trace the ten unpaired HTML entries from the previous site inventory. Never execute upstream code."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from importlib import import_module
from pathlib import Path
import json
import re
import sys

SELF=Path(__file__).resolve()
prior=SELF.with_name('datawhale-sites-20261227-review.json')
src=import_module('datawhale-sites-20261227')


class Shell(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts=[]
        self.text=[]
        self.targets=[]
        self.block=None

    def handle_starttag(self,name,attrs):
        d=dict(attrs)
        if name in ('script','style','title'):
            self.block=name
        if name=='script' and d.get('src'):
            self.scripts.append(d['src'])
        if name=='a' and d.get('href'):
            self.targets.append(d['href'])

    def handle_endtag(self,name):
        if name==self.block:
            self.block=None

    def handle_data(self,data):
        if not self.block and data.strip():
            self.text.append(' '.join(data.split()))


def audit():
    previous=json.loads(prior.read_bytes())
    docs=src.files()
    index=src.sources(docs)
    keys=[tuple(path.split('/',1)) for path,item in previous['otherHtml'].items() if not item['prior']]
    assert len(keys)==10
    def inspect(key):
        n,p=key
        doc=docs[n]
        f=index[key]
        assert doc['commit']==previous['commits'][n]
        data=src.load(doc,f)
        src.verify(data,f)
        html=data.decode('utf-8-sig')
        parse=Shell()
        parse.feed(html)
        parse.close()
        root=p.rsplit('/',1)[0]
        files={x['path']:x for x in doc['files']}
        entries={k:files[k]['blob_sha'] for k in [root+'/'+x for x in
                 ('README.md','index.md','_sidebar.md','_navbar.md','_coverpage.md','_footer.md')] if k in files}
        tags=[line.strip() for line in html.splitlines() if re.search(
               r'loadSidebar|loadNavbar|homepage:|coverpage:|basePath:|relativePath:|alias:|fallbackLanguages|startPath:|routes:',line)]
        return n+'/'+p,dict(commit=doc['commit'],blob=f['blob_sha'],bytes=len(data),sha256=src.sha(data),
                scripts=len(parse.scripts),anchors=len(parse.targets),docsify='$docsify' in html,
                entries=entries,visible=src.sha('\n'.join(parse.text).encode())),(parse.text,parse.scripts,tags)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for k,row,detail in pool.map(inspect,keys):
            yield k,row,detail


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    data={}
    for k,r,t in audit():
        print(k,r['docsify'],list(r['entries']),t,flush=True)
        data[k]=r
    result=dict(source=src.sha(prior.read_bytes()),program=src.sha(SELF.read_bytes()),items=data,
                files=len(data),bytes=sum(v['bytes'] for v in data.values()),executedUpstream=False)
    dest=SELF.with_suffix('.json')
    if dest.exists():
        assert result==json.loads(dest.read_bytes())
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write('\n')
