"""Acquire only the assigned primary sources; acquisition never marks reading."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from html.parser import HTMLParser

from pypdf import PdfReader

class MainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.skip = None
        self.parts, self.links, self.images = [], [], []
        self.link = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'main': self.active = True
        if not self.active: return
        if tag in ('script','style','noscript','svg'): self.skip = tag
        if self.skip: return
        if tag == 'a': self.link = {'url':attrs.get('href'), 'parts':[]}
        if tag == 'img': self.images.append(attrs)
    def handle_endtag(self, tag):
        if tag == self.skip: self.skip = None
        if tag == 'a' and self.link:
            self.links.append({'title':' '.join(self.link['parts']), 'url':self.link['url']})
            self.link = None
        if tag == 'main': self.active = False
    def handle_data(self, data):
        if self.active and not self.skip and data.strip():
            self.parts.append(data.strip())
            if self.link: self.link['parts'].append(data.strip())

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    ('v1', 'https://arxiv.org/pdf/2212.08073v1', 'pdf'),
    ('research-introduction', 'https://www.anthropic.com/research/constitutional-ai-harmlessness-from-ai-feedback', 'html'),
    ('constitution-blog', 'https://www.anthropic.com/news/claudes-constitution', 'html'),
    ('system-cards-index', 'https://www.anthropic.com/system-cards', 'html'),
]
for label, url, kind in SOURCES:
    base = '.references/papers' if kind == 'pdf' else '.references/anthropic'
    directory = ROOT / base / ('claude-constitutional-' + label)
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / ('source.' + kind)
    manifest = ROOT / 'research/manifests' / ('claude-constitutional-' + label + '.json')
    if manifest.exists():
        print(f'Preserved existing manifest: {manifest.name}')
        continue
    if source.exists():
        raise FileExistsError(f'Unmanifested existing source: {source}')
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero primary research'}), timeout=60) as response:
        payload = response.read()
        final_url = response.geturl()
    if kind == 'pdf' and not payload.startswith(b'%PDF-'):
        raise ValueError('Source was not a PDF')
    source.write_bytes(payload)
    record = {'source_url': url, 'resolved_url': final_url,
              'acquired_at': datetime.now(timezone.utc).isoformat(),
              'cache_path': source.relative_to(ROOT).as_posix(),
              'sha256': hashlib.sha256(payload).hexdigest(), 'bytes': len(payload),
              'state': 'acquired_not_read'}
    if kind == 'pdf':
        pdf = PdfReader(source)
        record['pages'] = len(pdf.pages)
        record['pdf_metadata'] = {str(k):str(v) for k,v in (pdf.metadata or {}).items()}
        for number, page in enumerate(pdf.pages, 1):
            (directory/f'page-{number:03}.txt').write_text(page.extract_text() or '', encoding='utf-8')
    else:
        parser = MainText()
        parser.feed(payload.decode('utf-8'))
        text = '\n'.join(parser.parts)+'\n'
        (directory/'text.txt').write_text(text, encoding='utf-8')
        links = parser.links
        (directory/'links.json').write_text(json.dumps(links,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        (directory/'images.json').write_text(json.dumps(parser.images,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        record['text_characters'] = len(text)
        record['links'] = len(links)
    manifest.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False))
