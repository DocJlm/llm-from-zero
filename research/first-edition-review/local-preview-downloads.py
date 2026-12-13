"""Local-only variant of reader-archive-audit-v1/check-production.py. Follow actual HTML download links and inspect relative Markdown file references in the delivered ZIPs."""
from collections import defaultdict
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import posixpath
import sys
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import urlopen
from zipfile import ZipFile

from markdown_it import MarkdownIt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DIST=Path(sys.argv[1])
port = int(sys.argv[2]) if len(sys.argv) > 2 else 4267
report_path = Path(sys.argv[3])
if not __debug__:
    raise RuntimeError("assertions required")
stamp = DIST.parent/(DIST.name+"-preview.json")
preview = json.loads(stamp.read_bytes())
assert preview["kind"]==DIST.name and preview["deployable"] is False and preview["uploaded"] is False
assert preview["driver"]==sha256((HERE/"local-book-preview.mjs").read_bytes()).hexdigest()
remote = {e["path"]:e for e in preview["virtual"]}
assert len(remote)==len(preview["virtual"])
BASE = f'http://127.0.0.1:{port}/llm-from-zero/'
parser=MarkdownIt('commonmark')


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs=[]
    def handle_starttag(self, tag, attrs):
        if tag=='a':
            href=dict(attrs).get('href','')
            if urlsplit(href).path.lower().endswith('.zip'):
                self.hrefs.append(href)


links=defaultdict(set)
for page in (DIST/'zh-cn').rglob('*.html'):
    path=page.relative_to(DIST).as_posix()
    anchors=Anchors()
    anchors.feed(page.read_text('utf8'))
    for href in anchors.hrefs:
        url=urljoin(BASE+path,href)
        if url.startswith(BASE):links[url].add(path)
rows=[]
missing=[]
for url,pages in sorted(links.items()):
    path=unquote(url.removeprefix(BASE))
    with urlopen(url,timeout=45) as stream:
        assert stream.status==200,url
        raw=stream.read()
    assert raw==(ROOT/'docs/public'/path).read_bytes(),path
    if path in remote:
        assert not (DIST/path).exists()
        assert len(raw)==remote[path]["bytes"] and sha256(raw).hexdigest()==remote[path]["sha256"]
    else:
        assert raw==(DIST/path).read_bytes(),path
    documents=checked=0
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None,path
        names=set(z.namelist())
        for name in sorted(names):
            if not (name.lower().endswith(('.md','.markdown')) or Path(name).name.lower() in {'license','licence','copying','license.txt'}):
                continue
            documents+=1
            text=z.read(name).decode('utf-8-sig')
            for block in parser.parse(text):
                for token in block.children or []:
                    if token.type not in ('link_open','image'):continue
                    href=token.attrGet('href' if token.type=='link_open' else 'src')
                    parts=urlsplit(href)
                    if not parts.path or parts.scheme or parts.netloc or parts.path.startswith('/'):continue
                    target=posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(parts.path)))
                    checked+=1
                    if not any(k in names for k in (target,target+'.md',target+'/index.md',target+'/README.md')) and not any(k.startswith(target+'/') for k in names):
                        missing.append(dict(archive=path,member=name,href=href))
    rows.append(dict(path=path,from_pages=sorted(pages),bytes=len(raw),sha256=sha256(raw).hexdigest(),
                     archive_members=len(names),documents=documents,relative_references=checked))
result=dict(commit=preview["commit"],local_only=True,port=port,virtual_downloads=sum(r["path"] in remote for r in rows),
            stamp=sha256(stamp.read_bytes()).hexdigest(),driver=sha256(Path(__file__).read_bytes()).hexdigest(),scope='Local ZIPs linked by rendered Chinese HTML anchors; top-level ZIP member integrity and relative file references in Markdown documents and license text. External URLs, anchors and nested ZIP internals excluded.',
            archives=len(rows),source_pages=len(set().union(*links.values())),relative_references=sum(r['relative_references'] for r in rows),
            markdown_and_license_documents=sum(r['documents'] for r in rows),missing=missing,files=rows)
report_path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print({k:v for k,v in result.items() if k not in ('files','scope')})
assert rows and not missing
