"""Check book download bytes and anchors in the rendered site. Never execute packaged code."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import posixpath
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import build_opener, ProxyHandler
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT/'docs/public'
DIST = ROOT/'docs/.vitepress/dist'
BASE = '/llm-from-zero/'
ORIGIN = 'http://127.0.0.1:4265'


def write(name, data):
    (HERE/name).write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())


def digest(stream):
    checksum = sha256()
    while block := stream.read(1024 * 1024):
        checksum.update(block)
    return checksum.hexdigest()


def archives():
    records = {}
    for path in sorted(PUBLIC.rglob('*.zip')):
        with path.open('rb') as stream:
            file_hash = digest(stream)
        with ZipFile(path) as package:
            files = [i for i in package.infolist() if not i.is_dir()]
            names = [i.filename for i in files]
            dup = [k for k,v in Counter(x.casefold() for x in names).items() if v>1]
            special = [n for n in names if PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n]
            bad_crc = package.testzip()
        records[path.relative_to(PUBLIC).as_posix()] = {
            'bytes': path.stat().st_size, 'sha256': file_hash, 'file_members': len(files),
            'uncompressed_bytes': sum(item.file_size for item in files), 'first_bad_crc':bad_crc,
            'casefold_collisions':dup, 'absolute_parent_or_backslash_paths':special}
    assert records
    write('archives.json',records)
    print('ZIPs',len(records),'bytes',sum(v['bytes'] for v in records.values()),
          'members',sum(v['file_members'] for v in records.values()))
    assert all(r['first_bad_crc'] is None and r['file_members'] for r in records.values())


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag=='a':
            href = dict(attrs).get('href')
            if href and unquote(urlsplit(href).path).lower().endswith('.zip'):
                self.hrefs.append(href)


def production():
    records = json.loads((HERE/'archives.json').read_bytes())
    inbound = defaultdict(set)
    external = defaultdict(set)
    pages = 0
    for page in sorted((DIST/'zh-cn').rglob('*.html')):
        pages += 1
        rel = page.relative_to(DIST).as_posix()
        route = rel.removesuffix('index.html') if rel.endswith('/index.html') else rel.removesuffix('.html')
        parser = Anchors()
        parser.feed(page.read_text('utf8'))
        for href in parser.hrefs:
            absolute = urlsplit(urljoin(ORIGIN+BASE+route,href))
            if absolute.netloc != urlsplit(ORIGIN).netloc:
                external[href].add(route)
                continue
            path = posixpath.normpath(unquote(absolute.path))
            assert path.startswith(BASE), (route,href)
            inbound[path.removeprefix(BASE)].add(route)
    assert pages and inbound.keys() <= records.keys(), sorted(inbound.keys()-records.keys())
    client = build_opener(ProxyHandler({}))
    observed = {}
    for name, r in records.items():
        with (DIST/name).open('rb') as file:
            assert digest(file)==r['sha256'],name
        with client.open(ORIGIN+BASE+quote(name,safe='/'),timeout=90) as reply:
            via_http = digest(reply)
            assert reply.status==200 and via_http==r['sha256'],name
        observed[name]={'source_dist_http_sha256':via_http,'pages_with_html_anchor':sorted(inbound[name])}
    report = {'scope':'All ZIPs in docs/public served from local production. Incoming links cover static HTML anchors under zh-cn; links created only on interaction are outside this inventory.',
              'rendered_pages':pages, 'public_zips':len(records),
              'zips_with_html_anchor':sum(bool(pages) for pages in inbound.values()),
              'distinct_page_archive_pairs':sum(map(len,inbound.values())),
              'zips_without_static_anchor':[p for p in records if not inbound[p]],
              'external_zip_anchors':{k:sorted(v) for k,v in external.items()},'files':observed}
    write('production.json',report)
    print({k:v for k,v in report.items() if k!='files'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',choices=('archives','production'))
    args = parser.parse_args()
    if args.stage == 'archives':
        archives()
    else:
        production()
