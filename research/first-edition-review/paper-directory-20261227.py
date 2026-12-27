"""Join catalog metadata, public responses and the rendered primary links for all current reading cards."""
from collections import Counter,defaultdict
from html import unescape
from importlib import import_module
from pathlib import Path
from urllib.parse import urldefrag
import re
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
source=import_module('reading-sources-20261227')
detail=import_module('primary-details-20261227')
FIRST=HERE/'paper-original-links-20261211.json'
BROWSER=HERE/'model-source-browser-20261227.json'
EXTRA=source.SELF.with_suffix('.json')
MORE=detail.SELF.with_suffix('.json')


def plain(title):
    return ' '.join(title.casefold().split())


def card_id(paper):
    slug=paper['slug']
    url=paper['originalUrl']
    assert slug.startswith('papers/')
    return slug,(url,paper['originalTitle'])


def metadata():
    rows=read(EXTRA)
    other=read(MORE)
    assert rows['driver']==digest(source.SELF) and other['driver']==digest(detail.SELF)
    assert rows['inherited']=={f.name:digest(f) for f in source.REVIEWS}
    assert rows['temporaryRemoved'] and other['temporaryRemoved']
    assert rows['catalog']==digest(source.links.CATALOG)
    old=source.shared()
    extra={r['url']:r for r in rows['records']}
    assert len(extra)==194 and old.keys().isdisjoint(extra)
    obs=old|extra
    pages,citations=source.records()
    assert set(citations)<=obs.keys()
    dynamic=read(BROWSER)
    assert digest(BROWSER)==read(source.REVIEWS[1])['renderedTitles']
    titles={r['url']:r for r in dynamic['items']}
    methods=Counter()
    expanded={}
    for url in citations:
        first=obs[url]
        r=first.get('title_check') or first
        assert r['url']==url
        if url==detail.DOI:
            assert first['status']==403 and first['final']==other['redirect']
            assert other['doiResponse']==302 and other['doi']==url
            assert obs[detail.LINK]['outcome']=='pdf_prefix' and other['copy']['url']==detail.LINK
            kind='publisher403'
        else:
            assert r['status'] in (200,206) and first['status'] in (200,206)
            kind=r['outcome']
            if kind=='other_prefix':
                assert url==other['metadata']['url'] and r['mime']=='application/json'
                assert other['metadata']['files']==88
                kind='modelMetadata'
            elif kind=='html_prefix_without_title':
                render=titles[url]
                assert render['final']==url and render['http']==200 and render['heading']
                expanded[url]=render['heading']
                kind='browserHeading'
            else:
                assert kind in ('html_title','pdf_prefix')
        methods[kind]+=1
    prior={p['slug']:(p['link'],p['title']) for row in read(FIRST)['records'] for p in row['papers']}
    cards=dict(map(card_id,pages.values()))
    assert len(prior)==141 and all(cards[k]==v for k,v in prior.items())
    additions={}
    for slug in sorted(cards.keys()-prior.keys()):
        uri,title=cards[slug]
        r=obs[uri].get('title_check') or obs[uri]
        if slug=='papers/flash-task-time':
            assert title==other['jointTitle'] and other['publisher'][0]['title']==r['title']!=title
            assert [s['url'] for s in pages[slug]['sources'][:2]]==[s['url'] for s in other['publisher']]
            how='combined title with one destination'
        elif slug=='papers/claude56-score-units':
            assert r['outcome']=='pdf_prefix' and r['final']==pages[slug]['sources'][0]['url']
            how='same PDF via publisher redirect'
        elif slug=='papers/eliza':
            assert uri==detail.DOI and pages[slug]['sources'][0]['url']==other['copy']['url']
            how='identifier and independently verified university PDF'
        else:
            assert plain(title) in plain(r['title']),(slug,r['title'])
            how='title in returned HTML'
        additions[slug]=dict(source=uri,title=title,method=how)
    assert len(additions)==11
    return dict(program=digest(SELF),source=source.PIN,previous=digest(FIRST),catalog=rows['catalog'],
                acquired=digest(EXTRA),details=digest(MORE),browser=digest(BROWSER),expanded=expanded,
                checked=methods,unchanged=len(prior),additional=additions,
                cards=len(pages),entries=sum(map(len,citations.values())),distinct=len(citations)),pages


def other_routes(page,anchors):
    url=page['originalUrl']
    if url in anchors:return 'same_address',[url]
    arxiv=re.fullmatch(r'https://arxiv\.org/abs/(\d+\.\d+v\d+)',url)
    acl=re.fullmatch(r'https://aclanthology\.org/([\w.-]+)/',url)
    if arxiv:
        choices=['https://arxiv.org/'+s+'/'+arxiv[1] for s in ('pdf','html')]
        kind='same_arxiv_revision'
    elif acl:
        choices=['https://aclanthology.org/'+acl[1]+'.pdf']
        kind='same_acl_identifier'
    else:
        slug=page['slug']
        kind,choices={
            'papers/eliza':('university_copy',[detail.LINK]),
            'papers/claude56-score-units':('publisher_pdf',[page['sources'][0]['url']]),
            'papers/maml':('pmlr_pdf',['https://proceedings.mlr.press/v70/finn17a/finn17a.pdf']),
            'papers/attention-all-you-need':('neurips_pdf',[url.replace('/hash/','/file/').replace('-Abstract.html','-Paper.pdf')]),
            'papers/numina-aimo':('fixed_blog_source',[page['sources'][0]['url']])
        }[slug]
    options=sorted(anchors.intersection(choices))
    assert options,(page['slug'],choices)
    return kind,options


def inspect(root,rows):
    text=(root/'zh-cn/papers/index.html').read_text('utf8')
    cards={}
    for line in re.findall(r'<li\b[^>]*>(.*?)</li>',text,re.S):
        page=re.search(r'<a\b[^>]*?href="/llm-from-zero/zh-cn/(papers/[^"#]+)"',line)
        ref=re.search(r'<small\b[^>]*>原始资料 · <a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>',line,re.S)
        if not page or not ref:continue
        key=page[1]
        assert key not in cards
        cards[key]=(unescape(ref[1]),unescape(ref[2]))
    assert cards==dict(map(card_id,rows.values())),(len(cards),len(rows))
    total=0
    methods=Counter()
    changed={}
    for slug,page in rows.items():
        data=(root/'zh-cn'/(slug+'.html')).read_text('utf8')
        links={unescape(a) for a in re.findall(r'<a\b[^>]*?href="([^"]+)"',data)}
        for item in page['sources']:
            assert item['url'] in links,(slug,item['url'])
            total+=1
        kind,found=other_routes(page,links)
        methods[kind]+=1
        if kind!='same_address':changed[slug]=dict(kind=kind,destination=found)
    assert sum(methods.values())==152 and total==462
    return dict(primary=methods,alternates=changed,placements=total)


def verify(work):
    report,pages=metadata()
    src=read(work/'build.json')
    site,=work.glob('pages-*')
    assert src['private']==source.PIN and src['manifest']==digest(site/'manifest.json')
    report.update(reader=src['source'],manifest=src['manifest'],rendered=inspect(site/'pages',pages))
    write(work/'paper-links.json',report)
    print(report['rendered']['primary'],report['checked'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    if len(sys.argv)==1:
        record,_=metadata()
        print(record['checked'],record['cards'])
    else:verify(Path(sys.argv[1]).resolve(strict=True))
