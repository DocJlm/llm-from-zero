"""Review the arXiv revision history for model-page citations. No PDF or author data saved."""
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import gzip
import html
import json
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve()
CATALOG = ROOT/'docs/.vitepress/theme/data/catalog.json'
PIN = '57a739dba00558024cad282c27e8851f6fa557b4'


def sha(data):
    return sha256(data).hexdigest()


def scope():
    pages = [p for p in json.loads(CATALOG.read_bytes()) if p['kind'] == 'model']
    rows = []
    by_id = {}
    for page in pages:
        for i, source in enumerate(page['sources'], 1):
            link = source['url']
            u = urlsplit(link)
            kind = 'other'
            if u.netloc == 'arxiv.org':
                m = re.fullmatch(r'/(?:html|abs|pdf)/(\d{4}\.\d{4,5})(?:v(\d+))?(?:\.pdf)?', u.path)
                assert m, link
                paper, version = m.groups()
                kind = 'arxiv_version' if version else 'arxiv_unversioned'
                item = dict(page=page['slug'], position=i, version=int(version) if version else None)
                by_id.setdefault(paper, []).append(item)
            elif u.netloc in {'github.com', 'huggingface.co'}:
                if re.search(r'/(?:blob|tree|resolve|commit|raw)/[0-9a-f]{40}(?:/|$)', u.path):
                    kind = 'revision_40hex'
                elif re.search(r'/(?:blob|tree)/v\d+\.\d+\.\d+/', u.path):
                    kind = 'version_tag'
            rows.append((page['slug'], i, link, kind))
    assert (len(pages), len(rows), len(by_id)) == (103, 453, 116)
    return dict(pin=PIN, catalog=sha(CATALOG.read_bytes()), script=sha(HERE.read_bytes()),
                locationCount=len(rows), uniqueUrls=len({r[2] for r in rows}),
                kinds=dict(Counter(r[3] for r in rows)), references=by_id)


def revisions(data, paper):
    text = (gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data).decode()
    match = re.search(r'<meta\s+name="citation_arxiv_id"\s+content="([^"]+)"', text, re.I)
    if not match or match[1] != paper:
        raise ValueError('paper')
    section = re.search(r'<div class="submission-history"[^>]*>(.+?)</div>', text, re.S)
    if not section:
        raise ValueError('section')
    s = ' '.join(html.unescape(re.sub('<[^>]+>', ' ', section[1])).split())
    fields = re.findall(r'\[v(\d+)\]\s+([A-Za-z]{3}, \d{1,2} [A-Za-z]{3} \d{4} \d\d:\d\d:\d\d UTC)', s)
    if not fields or [int(k) for k, _ in fields] != list(range(1, 1 + len(fields))):
        raise ValueError('history')
    if len(fields) != len(re.findall(r'\[v\d+\]', s)):
        raise ValueError('count')
    dates = [parsedate_to_datetime(date).isoformat() for _, date in fields]
    if dates != sorted(dates):
        raise ValueError('order')
    return dates


def collect(report, out):
    import subprocess
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip() == PIN
    assert not out.exists()
    start = time.monotonic()
    results = report['results'] = {}
    for number, paper in enumerate(report['references']):
        if number:
            time.sleep(max(0, 3.5 - (time.monotonic() - start)))
        start = time.monotonic()
        url = 'https://arxiv.org/abs/' + paper
        row = results[paper] = dict(checked=datetime.now(timezone.utc).isoformat(timespec='seconds'))
        try:
            req = Request(url, headers={'User-Agent': 'llm-from-zero/1.0 (manual citation review; arxiv abstract pages)'})
            with urlopen(req, timeout=15) as response:
                row['status'] = response.status
                if response.url != url:
                    raise ValueError('redirect')
                raw = response.read(500001)
                if len(raw) > 500000:
                    raise ValueError('length')
                row.update(bytes=len(raw), sha256=sha(raw))
                row['dates'] = revisions(raw, paper)
        except Exception as exc:
            row['error'] = getattr(exc, 'code', None) or (str(exc) if type(exc) is ValueError else type(exc).__name__)
        if number % 12 == 0 or 'error' in row:
            print(number+1, paper, len(row.get('dates', [])), row.get('error'), flush=True)
        if row.get('error') in (403, 429) or (number >= 4 and all('error' in v for v in list(results.values())[-5:])):
            break
    with out.open('x', encoding='utf8', newline='\n') as f:
        print(json.dumps(report, ensure_ascii=False, indent=2), file=f)


def inspect(report):
    expected = scope()
    assert expected == {k: report[k] for k in expected}
    results = report['results']
    counts = Counter()
    for paper, items in report['references'].items():
        dates = results.get(paper, {}).get('dates', [])
        if dates:
            assert re.fullmatch('[0-9a-f]{64}', results[paper]['sha256'])
        for item in items:
            v = item['version']
            state = ('unknown' if not dates else 'floating' if v is None else 'not_listed' if v > len(dates)
                     else 'later_exists' if v < len(dates) else 'matches')
            if state != 'matches':
                print(state, paper, item['page'], v, len(dates))
            counts[state] += 1
    assert sum(counts.values()) == 124
    print(report['kinds'], len(results), sum('dates' in r for r in results.values()), dict(counts))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    output = HERE.with_suffix('.json')
    if sys.argv[1:] == ['--collect']:
        collect(scope(), output)
    else:
        assert not sys.argv[1:]
    inspect(json.loads(output.read_bytes()))
