"""Compare every rendered bibliography to the catalog in an isolated reader checkout."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
reader=import_module('reader-voice-20261228-reader')
JS=SELF.with_suffix('.js')


class SourceList(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active=False
        self.opened=0
        self.sources=[]
        self.search=0
        self.field=None
        self.row=None

    def handle_starttag(self, name, attrs):
        a=dict(attrs)
        if name=='details' and 'source-list' in a.get('class','').split():
            self.active=True
            self.opened+=1
        if not self.active:
            return
        if name=='input' and a.get('type')=='search':
            self.search+=1
        if name=='li':
            assert self.row is None
            self.row={'title':'','host':'','version':''}
        if self.row is not None:
            if name=='a':
                assert a['target']=='_blank' and {'noopener','noreferrer'}<=set(a['rel'].split())
                assert 'url' not in self.row
                self.row['url']=a['href']
                self.field='title'
            if name=='span':
                assert a['class'] in ('version','host')
                self.field=a['class']

    def handle_data(self,data):
        if self.active and self.field:
            self.row[self.field]+=data

    def handle_endtag(self,name):
        if not self.active:
            return
        if name in ('a','span'):
            self.field=None
        if name=='li':
            self.sources.append(self.row)
            self.row=None
        if name=='details':
            self.active=False


def normalized(s):
    u=urlsplit(s['url'])
    assert u.scheme in ('https','http') and u.hostname and not u.username and not u.password
    return dict(title=s['title'].strip(),url=s['url'],host=u.hostname+(' · HTTP' if u.scheme=='http' else ''),
                version=str(s['version']).strip().removesuffix('T00:00:00.000Z'))


def inspect(pages, catalog):
    tally,forms,titles=Counter(),Counter(),Counter()
    seen=set()
    fragments=0
    signature=sha256()
    probes={}
    for item in read(catalog):
        kind=item['kind']
        path=item['slug']
        sources=[normalized(x) for x in item.get('sources',[])]
        if not sources:
            assert kind=='navigation'
            continue
        doc=(pages/'zh-cn'/(path+'.html')).read_text('utf8')
        start=doc.index('<details class="source-list"')
        assert doc.count('<details class="source-list"')==1
        out=SourceList()
        out.feed(doc[start:doc.index('</details>',start)+10])
        out.close()
        assert out.opened==1 and not out.active and out.search==int(len(sources)>8)
        assert len(out.sources)==len(sources)
        for position,(r,s) in enumerate(zip(out.sources,sources,strict=True)):
            assert r==s,(path,position,r,s)
            seen.add(s['url'].split('#',1)[0])
            fragments+=int('#' in s['url'])
        titles[kind]+=1
        tally[kind]+=len(out.sources)
        signature.update(json.dumps([path,out.sources],sort_keys=True).encode())
        if out.search:
            forms[kind]+=1
        if kind not in probes or len(probes[kind]['sources'])<len(sources):
            probes[kind]={'slug':path,'sources':sources}
    assert sum(titles.values())==553 and tally=={'course':985,'model':473,'paper':462,'lab':360,'resource':5}
    assert len(seen)==1497 and fragments==79 and sum(forms.values())==20
    return dict(pages=titles,placements=tally,filterPages=forms,urls=len(seen),fragments=fragments,
                sha256=signature.hexdigest(),catalog=digest(catalog)),list(probes.values())


def main(work,cli):
    build,site=reader.locate(work)
    root,_=reader.receiver.locate(work)
    catalog=Path('docs/.vitepress/theme/data/catalog.json')
    assert digest(root/catalog)==digest(ROOT/catalog)
    info,probes=inspect(site/'pages',root/catalog)
    print(info,flush=True)
    http=reader.http
    args=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',probes=probes)
    script=work/JS.name
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(args,ensure_ascii=False)),'utf8')
    with http.serve(work,site/'pages'):
        visits=http.cli_run.exercise(str(cli),script)
    assert len(visits['cases'])==10 and not visits['errors'],visits['errors'][:3]
    assert sum(len(row['counts']) for row in visits['cases'])==32
    write(work/'source-list.json',dict(manifest=build['manifest'],report=info,visits=visits,driver=digest(SELF),script=digest(JS)))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
