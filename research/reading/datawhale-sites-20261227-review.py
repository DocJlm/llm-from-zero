"""Map rendered articles, exercises, navigation and code back to the fixed manuscripts."""
from collections import Counter
from html import unescape
from importlib import import_module
import json
from pathlib import Path
import re
import sys
import textwrap
import unicodedata
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
import bs4

HERE=Path(__file__).resolve()
book=import_module('datawhale-sites-20261227')
textlog=import_module('datawhale-texts-20261227')
REFERENCE=book.ROOT/'research/manifests/datawhale-texts-20261227.json'
EXPORTED='docs/_sources/'
EXERCISE='docs/第四章/4.4 FashionMNIST图像分类.html'
OLDER='docs/第四章/基础实战——FashionMNIST时装分类.html'


def checksum(value):
    return book.sha(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())


def normalized(value):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',unescape(value))).lower()


def find_lines(source,rows,raw):
    lines=raw.strip('\n').splitlines()
    if not lines:
        return 'empty',[]
    def standard(items):
        return textwrap.dedent('\n'.join(r.rstrip() for r in items)).strip('\n')
    target=standard(lines)
    hits=[]
    for i,line in enumerate(rows):
        if line.strip()==lines[0].strip() and standard(rows[i:i+len(lines)])==target:
            hits.append(i+1)
    assert hits,(len(lines),book.sha(raw.encode()))
    return ('direct' if raw.rstrip('\n') in source else 'indent'),hits


def manual_delta(p,rows,part):
    assert p=='docs/第六章/6.6 使用argparse进行调参.html'
    if rows[58].replace('不实用','不使用')==part:
        return 59
    assert rows[152].replace('步的了解','步地了解').replace('大家可以点击','可以点击').replace('连接','链接')==part
    return 153


def sources(n,p,docs,rows,exports):
    r=docs[n]['repository']
    mapped=exports.get(p) if n==book.BOOKS[1] else None
    key=(r,mapped or p)
    if mapped:
        assert (book.REF/r/p).read_bytes()==(book.REF/r/mapped).read_bytes()
    trace=[]
    while True:
        status,record=textlog.classify(key,rows)
        assert record is not None and record['commit']==docs[n]['commit']
        target=[key[1],status,[[fn,i] for rec,fn,i in rows[key] if rec['status']==status]]
        assert target not in trace
        trace.append(target)
        if status!='duplicate':
            assert status in ('full_text_read','non_tutorial')
            return trace
        key=textlog.resolve(key,record,{doc['repository']:doc for doc in docs.values()})
        assert key[0]==r


def compare(n,docs,rows,exports,inputs):
    def data(p):
        return inputs[n,p]
    def index_field(name):
        raw=data('docs/searchindex.js')
        start=re.search(r'[,{]'+name+r':\[',raw).end()-1
        return json.JSONDecoder().raw_decode(raw[start:])[0]
    ids=index_field('docnames')
    filenames=index_field('filenames')
    assert len(ids)==len(set(ids))==len(filenames)==len(index_field('titles'))
    for doc,filename in zip(ids,filenames):
        assert filename.replace('\\','/')==doc+'.md'
    indexed={'docs/'+doc+'.html' for doc in ids}
    pages={}
    for key,p in inputs:
        if key!=n or not p.endswith('.html'):
            continue
        if p in ('docs/genindex.html','docs/search.html','docs/_static/sbt-webpack-macros.html','docs/_static/webpack-macros.html'):
            continue
        soup=BeautifulSoup(data(p),'html.parser')
        main,=soup.select('main#main-content')
        for el in main.select('a.headerlink,script,style'):
            el.decompose()
        pages[p]=main
    assert indexed<=pages.keys()
    links=[]
    reached=set()
    for p,a in pages.items():
        for elem in a.select('.toctree-wrapper a'):
            dest=urlsplit(urljoin('https://example.org/'+p,elem['href']))
            page=unquote(dest.path).lstrip('/')
            assert dest.hostname=='example.org' and page in pages
            if dest.fragment:
                assert pages[page].find(id=unquote(dest.fragment)) is not None
            reached.add(page)
            links.append([p,page,dest.fragment])
    counts=Counter()
    pre=Counter()
    marks=Counter()
    pairs={}
    extras=[]
    labels=[]
    for p,main in pages.items():
        file=EXPORTED+p[5:-5]+'.md.txt'
        for nav in main.select('.toctree-wrapper'):
            nav.decompose()
        article=data(file).replace('\r\n','\n')
        lines=article.splitlines()
        clean=normalized(article)
        trace=sources(n,file,docs,rows,exports)
        marks[trace[-1][1]]+=1
        if p==EXERCISE:
            exercise=[item.get_text(strip=True) for item in main.select('ol li')[-8:]]
            nums=[329,330,331,332,333,336,337,338]
            assert exercise==[re.sub(r'^\d+\.\s*','',lines[k-1]) for k in nums]
            assert '作业' in main.get_text() and '作业' not in pages[OLDER].get_text()
            labels=[dict(line=k,kind='training' if j<5 else 'inference',sha256=book.sha(part.encode()))
                    for j,(k,part) in enumerate(zip(nums,exercise))]
        pieces=list(main.stripped_strings)
        for raw in pieces:
            counts['fragments']+=1
            if normalized(raw) in clean:
                counts['contained']+=1
            elif normalized(raw.replace('\\begin{split}','').replace('\\end{split}','')) in clean:
                counts['math']+=1
            elif raw=='备注' and raw in [el.get_text(strip=True) for el in main.select('.admonition.note .admonition-title')]:
                counts['note']+=1
            else:
                number=manual_delta(p,lines,raw)
                extras.append([p,number])
                counts['reworded']+=1
        blocks=[]
        for elem in main.select('pre'):
            value=elem.get_text()
            tag,positions=find_lines(article,lines,value)
            pre[tag]+=1
            blocks.append([tag,positions,book.sha(value.encode())])
        pairs[p]=dict(file=file,trace=trace,fragments=len(pieces),pre=len(blocks),
                      blocks=checksum(blocks),index=p in indexed,contents=p in reached)
    unpaired={}
    paired={v['file'] for v in pairs.values()}
    for key,f in inputs:
        if key==n and f.endswith(('.md.txt','.rst.txt')) and f not in paired:
            unpaired[f]=sources(n,f,docs,rows,exports)
    return dict(pages=len(pages),searched=len(indexed),unsearchable=sorted(pages.keys()-indexed),
                links=len(links),linked=len(reached),targets=checksum(links),status=marks,
                rendered=counts,blocks=pre,edits=extras,homework=labels,articles=pairs,otherSources=unpaired)


def inspect(folder):
    docs=book.files()
    plan=book.sources(docs)
    state=json.loads(REFERENCE.read_bytes())
    assert state['program']==book.sha(Path(textlog.__file__).read_bytes())
    exports={k:v for k,v,_ in state['literalCopies']}
    assert len(exports)==65
    _,old,rows,_=textlog.index()
    assert all(doc['commit']==old[doc['repository']]['commit'] for doc in docs.values())
    inputs={}
    inventory=[]
    for (n,p),entry in sorted(plan.items()):
        data=(folder/entry['blob_sha']).read_bytes()
        book.verify(data,entry)
        inputs[n,p]=data.decode('utf-8-sig')
        inventory.append([n,p,len(data),entry['blob_sha'],book.sha(data)])
    assert len(inputs)==357 and len({e[3] for e in inventory})==345
    results={n:compare(n,docs,rows,exports,inputs) for n in book.BOOKS}
    a,b=results.values()
    assert (a['pages'],a['searched'],a['linked'],a['links'])==(17,17,16,16)
    assert (b['pages'],b['searched'],b['linked'],b['links'])==(78,71,63,338)
    assert b['blocks']=={'direct':624,'indent':74,'empty':8}
    assert len(b['homework'])==8
    assert not a['edits'] and [k for p,k in b['edits']]==[59,153]
    catalog={}
    other={}
    for (n,p),s in inputs.items():
        if p.endswith('.po'):
            assert p.endswith('/LC_MESSAGES/booktheme.po')
            keys=re.findall(r'^msgid (.+)$',s,re.M)
            assert len(keys)==len(set(keys))
            catalog[n,p]=sorted(keys)
        if p.endswith('.html') and n not in book.BOOKS:
            soup=BeautifulSoup(s,'html.parser')
            visible=soup.get_text(' ',strip=True)
            prior=[[status['status'],fn,j] for status,fn,j in rows.get((docs[n]['repository'],p),[])]
            other[n+'/'+p]=dict(staticCharacters=len(visible),pre=len(soup.select('pre')),
                        mentions=len(re.findall('练习|习题|作业|思考题',visible)),docsify='docsify' in s.lower(),prior=prior)
    assert len(other)==41 and len(catalog)==90
    assert all(catalog[book.BOOKS[1],p]==values for (n,p),values in catalog.items())
    menu=sorted({k for v in catalog.values() for k in v})
    scripts=sorted(p for n,p in inputs if n==book.BOOKS[0] and p.endswith('.js'))
    assert scripts==sorted(p for n,p in inputs if n==book.BOOKS[1] and p.endswith('.js'))
    print('PO',len(menu),'scripts',len(scripts),'others',len(other),flush=True)
    for n,x in results.items():
        print(n,x['rendered'],x['status'],x['blocks'],flush=True)
    return dict(program=book.sha(HERE.read_bytes()),fetch=book.sha(book.HERE.read_bytes()),
        ledger=book.sha(REFERENCE.read_bytes()),parser=bs4.__version__,
        commits={n:docs[n]['commit'] for n in sorted({v[0] for v in inventory})},
        entries=len(plan),distinct=len({r[3] for r in inventory}),bytes=sum(r[2] for r in inventory),
        raw=checksum(inventory),books=results,otherHtml=other,
        menus=len(catalog),menuKeys=len(menu),javascript=scripts,executedUpstream=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    root=Path(sys.argv[1]).resolve(strict=True)
    result=inspect(root)
    dest=HERE.with_suffix('.json')
    if dest.exists():
        assert result==json.loads(dest.read_bytes())
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write('\n')
