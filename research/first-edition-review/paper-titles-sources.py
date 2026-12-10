"""Verify primary titles, fixed versions and the scope of the frontmatter edit."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit
import unicodedata
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from part17_reader_zip import HERE, ROOT, digest, read, write

BASE = '8ec8c00d1e478f15021f1f4d153e50f11a35d5d9'
SOURCES = ROOT/'research/manifests'
CATALOG = ROOT/'docs/.vitepress/theme/data/catalog.json'
NS = '{http://www.w3.org/2005/Atom}'


def old_bytes(file):
    return subprocess.check_output(['git','show',BASE+':'+file.relative_to(ROOT).as_posix()],cwd=ROOT)


def frozen(file, record):
    data = file.read_bytes()
    assert len(data)==record['bytes'] and sha256(data).hexdigest()==record['sha256'],file
    return data


def feed_titles():
    receipt = read(SOURCES/'arxiv-paper-card-titles-20261210.json')
    raw = frozen(ROOT/receipt['cache'], receipt)
    records = {}
    for entry in ElementTree.fromstring(raw).findall(NS+'entry'):
        version = urlsplit(entry.findtext(NS+'id')).path.rsplit('/',1)[1]
        assert re.fullmatch(r'\d{4}\.\d{4,5}v\d+', version) and version not in records
        records[version] = ' '.join(entry.findtext(NS+'title').split())
    return records


def squeeze(text):
    return ' '.join(unicodedata.normalize('NFKC',text).split())


def records_for_route(data, route):
    if isinstance(data,list):
        for item in data:
            yield from records_for_route(item,route)
    elif isinstance(data,dict):
        if data.get('customUrl')==route:
            yield data
        for item in data.values():
            yield from records_for_route(item,route)


def publisher_titles():
    titles = {}
    for item in read(SOURCES/'paper-publisher-titles-20261210.json')['files']:
        path = ROOT/item['path']
        data = frozen(path,item)
        method = item['method']
        wanted = item['title']
        if method=='pdf-first-page':
            # The first-page title strip was inspected as well as the extracted text.
            page = subprocess.check_output(['pdftotext','-f','1','-l','1','-layout','-enc','UTF-8',str(path),'-'])
            assert squeeze(wanted).casefold() in squeeze(page.decode('utf8')).casefold(),item['id']
        elif method=='pinned-readme-heading':
            assert wanted==next(s[2:].strip() for s in data.decode('utf8').splitlines() if s.startswith('# '))
        elif method=='frozen-publisher-record':
            pointer = item['publisher_record']
            file = ROOT/pointer['path']
            assert digest(file)==pointer['sha256']
            article,=records_for_route(read(file),pointer['route'])
            assert (article['id'],article['publishVersionId'],article['title'])==(pointer['id'],pointer['version'],wanted)
            assert item['url'].endswith('/'+article['customUrl'])
        else:
            doc = BeautifulSoup(data,'html.parser')
            if method=='citation_title':
                actual=doc.select_one('meta[name="citation_title"]')['content']
            else:
                assert method=='page-heading'
                headings=[s.get_text(' ',strip=True) for s in doc.select('h1') if s.get_text(strip=True)]
                actual=' '.join(headings) if item['id']=='paper-mistral-ocr' else headings[0]
            assert squeeze(actual)==squeeze(wanted),item['id']
        assert item['id'] not in titles
        titles[item['id']] = item
    return titles


def check():
    old = {r['id']:r for r in json.loads(old_bytes(CATALOG))}
    new = {r['id']:r for r in read(CATALOG)}
    assert old.keys()==new.keys()
    arxiv = feed_titles()
    publisher = publisher_titles()
    ids = Counter()
    changes = []
    other = Counter()
    for name, current in new.items():
        before=old[name]
        assert {k:v for k,v in current.items() if k!='originalTitle'}=={k:v for k,v in before.items() if k!='originalTitle'}
        if current['kind']!='paper':
            assert current==before
            continue
        url=current['originalUrl']
        if urlsplit(url).hostname=='arxiv.org':
            version = urlsplit(url).path.rsplit('/',1)[1].removesuffix('.pdf')
            title=arxiv[version]
            ids[version]+=1
            method='arxiv-version'
        else:
            item=publisher[name]
            assert item['url']==url
            title=item['title']
            method=item['method']
            other[method]+=1
        assert current['originalTitle']==title,name
        if before['originalTitle']!=title:
            file=ROOT/'docs/zh-cn'/(current['slug']+'.md')
            original=old_bytes(file)
            # Ignore exactly the frontmatter line carrying the title; preserve every other byte.
            pattern=rb'(?m)^[ \t]*"?originalTitle"?[ \t]*:[^\r\n]*'
            assert len(re.findall(pattern,original))==len(re.findall(pattern,file.read_bytes()))==1
            assert re.sub(pattern,b'',file.read_bytes())==re.sub(pattern,b'',original),file
            changes.append(dict(id=name,method=method,previous=before['originalTitle'],verified=title,url=url))
    assert set(ids)==arxiv.keys() and sum(other.values())==len(publisher)
    return dict(baseline=BASE, catalog=digest(CATALOG), paper_pages=sum(ids.values())+len(publisher),
                arxiv_pages=sum(ids.values()), arxiv_versions=len(arxiv), shared={k:v for k,v in ids.items() if v>1},
                publisher_methods=dict(other), revised=len(changes), changes=changes,
                scope='仅校主资料的题名和出处。合读页的次级来源、全文技术结论、截稿与首次阅读日期未据此重新验收。')


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--write'])
    result=check()
    out=Path(__file__).with_suffix('.json')
    if sys.argv[1:]:
        write(out,result)
    else:
        assert result==read(out)
    print(result['paper_pages'],result['arxiv_versions'],result['publisher_methods'],result['revised'])
