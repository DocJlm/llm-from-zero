"""Check source labels at the recorded revision, keeping the first pass intact."""
from collections import Counter
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path
from urllib.request import Request, urlopen
import json
import re
import sys
import time

base = import_module('model-versions-20261227')
SELF = Path(__file__).resolve()
original = base.HERE.with_suffix('.json')
second = SELF.with_suffix('.json')


def expand(raw):
    assert not second.exists()
    report = dict(base=base.sha(original.read_bytes()), script=base.sha(SELF.read_bytes()), results={})
    for paper, row in raw['results'].items():
        if row.get('error') not in ('length', 'TimeoutError', 'URLError', 502, 503, 504):
            continue
        time.sleep(3.6)
        url = 'https://arxiv.org/abs/' + paper
        answer = report['results'][paper] = dict(checked=datetime.now(timezone.utc).isoformat(timespec='seconds'))
        try:
            req = Request(url, headers={'User-Agent': 'llm-from-zero/1.0 (manual citation review; arxiv abstract pages)'})
            with urlopen(req, timeout=25) as response:
                assert response.url == url and response.status == 200
                data = response.read(4000001)
                assert len(data) <= 4000000
                answer.update(status=response.status, bytes=len(data), sha256=base.sha(data),
                              dates=base.revisions(data, paper))
        except Exception as exc:
            answer['error'] = getattr(exc, 'code', None) or type(exc).__name__
        print(paper, answer, flush=True)
        if answer.get('error') in (403, 429):
            break
    with second.open('x', encoding='utf8', newline='\n') as f:
        print(json.dumps(report, ensure_ascii=False, indent=2), file=f)


def apply(raw):
    report = json.loads(second.read_bytes())
    assert report['base'] == base.sha(original.read_bytes()) and report['script'] == base.sha(SELF.read_bytes())
    for paper, row in report['results'].items():
        assert 'error' in raw['results'][paper]
        raw['results'][paper] = row
    base.inspect(raw)
    pages = {p['slug']: p for p in json.loads(base.CATALOG.read_bytes()) if p['kind'] == 'model'}
    exact = Counter()
    versions = Counter()
    for paper, items in raw['references'].items():
        history = raw['results'].get(paper, {}).get('dates', [])
        for item in items:
            row = pages[item['page']]['sources'][item['position'] - 1]
            assert paper in row['url']
            label = str(row['version'])
            v = item['version']
            if v is None or v > len(history):
                continue
            dates = re.findall(r'(?<!\d)(20\d\d-\d\d-\d\d)(?!\d)', label)
            if dates:
                match = history[v-1][:10] in dates
                exact[match] += 1
                if not match:
                    print('inspect date', item['page'], paper, label, history[v-1])
            labels = re.findall(r'(?<![A-Za-z0-9])v([1-9]\d*)(?![\d.])', label)
            if labels:
                match = str(v) in labels
                versions[match] += 1
                if not match:
                    print('inspect version', item['page'], paper, label)
    print('exact dates', dict(exact), 'version labels', dict(versions))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    data = json.loads(original.read_bytes())
    if sys.argv[1:] == ['--collect']:
        expand(data)
    else:
        assert not sys.argv[1:]
    apply(data)
