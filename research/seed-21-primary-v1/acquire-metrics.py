"""Cache primary metric sources; acquisition gives no reading credit."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener, ProxyHandler, Request
import datetime
import hashlib
import json

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references/seed-21-primary-v1'

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.headings = []
        self.heading = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('head', 'script', 'style', 'annotation'):
            self.skip += 1
        if self.skip:
            return
        if tag in ('section', 'h1', 'h2', 'h3', 'h4', 'p', 'tr', 'li', 'br'):
            self.parts.append('\n')
        if tag in ('td', 'th'):
            self.parts.append(' | ')
        if tag == 'section':
            self.parts.append('[SECTION ' + a.get('id', '') + ']\n')
    def handle_endtag(self, tag):
        if tag in ('head', 'script', 'style', 'annotation'):
            self.skip = max(0, self.skip - 1)
        if not self.skip and tag in ('h1', 'h2', 'h3', 'h4', 'p', 'tr', 'li'):
            self.parts.append('\n')
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
records = []
for name, ident in [('workspace', '2605.03596v1'), ('program', '2605.03546v1'), ('claw', '2604.06132v1')]:
    url = 'https://arxiv.org/html/' + ident
    with opener.open(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=55) as response:
        raw = response.read()
        final = response.url
    assert b'<article' in raw and b'ltx_document' in raw
    parser = Text()
    parser.feed(raw.decode('utf-8'))
    rendered = '\n'.join(x.strip() for x in ''.join(parser.parts).splitlines() if x.strip()) + '\n'
    for suffix, content, kind in [('html', raw, 'primary_HTML'), ('txt', rendered.encode('utf-8'), 'derived_text')]:
        p = C / 'metrics' / (name + '.' + suffix)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(content)
        records.append({'path': p.relative_to(R).as_posix(), 'url': url, 'final_url': final,
                        'kind': kind, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest(),
                        'status_at_acquisition': 'not_read'})
    print(name, len(raw), len(rendered.splitlines()), flush=True)
out = D / 'metric-acquisition.json'
assert not out.exists()
out.write_text(json.dumps({'retrieved_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          'files': records, 'full_paper_reading_credit': 0}, ensure_ascii=False, indent=2) + '\n',
               encoding='utf-8', newline='\n')
