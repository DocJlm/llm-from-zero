"""Acquire linked OBELICS supplement and map repeated pages without claiming new reading."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urljoin
from urllib.request import ProxyHandler, Request, build_opener, install_opener, urlopen
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/multimodal-instruction/obelics-primary-v1'
OUT = ROOT / '.references/multimodal-instruction/obelics-supplement-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-instruction-obelics-supplement-v1.json'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href', '')
            if 'Supplemental-Datasets_and_Benchmarks.pdf' in href:
                self.urls.append(href)


def main():
    assert not MANIFEST.exists()
    spec = importlib.util.spec_from_file_location('primary', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    install_opener(build_opener(ProxyHandler({'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'})))
    parser = Links()
    parser.feed((BASE / 'publication.html').read_text(encoding='utf-8'))
    assert len(parser.urls) == 1
    url = urljoin('https://proceedings.neurips.cc/', parser.urls[0])
    # HEAD verified 36,140,372 bytes; the generic helper's 30 MB cap is too small.
    path = OUT / 'supplement-neurips2023.pdf'
    if path.exists():
        raw = path.read_bytes()
        record = json.loads(path.with_suffix('.pdf.request.json').read_text(encoding='utf-8'))
    else:
        with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reading/1.0'}), timeout=60) as response:
            raw = response.read(64_000_001)
            assert len(raw) <= 64_000_000
            record = dict(url=url, effective_url=response.url, http_status=response.status,
                          acquired_utc=datetime.now(timezone.utc).isoformat(), reading_status='acquired_not_read')
        helper.save(path, raw)
        record['identity'] = helper.identity(path)
        helper.save(path.with_suffix('.pdf.request.json'), (json.dumps(record, indent=2) + '\n').encode('utf-8'))
    assert raw.startswith(b'%PDF-')
    reader = PdfReader(OUT / 'supplement-neurips2023.pdf')
    assert 1 <= len(reader.pages) <= 80
    texts = []
    for number, page in enumerate(reader.pages, 1):
        path = OUT / 'text' / f'page-{number:02}.txt'
        helper.save(path, (page.extract_text(extraction_mode='layout') + '\n').encode('utf-8'))
        texts.append(dict(page=number, identity=helper.identity(path), status='extracted_not_read'))
    renderer = shutil.which('pdftoppm')
    assert renderer
    (OUT / 'pages').mkdir(exist_ok=True)
    images = sorted((OUT / 'pages').glob('page-*.png'))
    if len(images) != len(reader.pages):
        process = subprocess.run([renderer, '-r', '150', '-png', str(OUT / 'supplement-neurips2023.pdf'), str(OUT / 'pages/page')], capture_output=True, check=True)
        helper.save(OUT / 'render.stderr.txt', process.stderr)
    images = sorted((OUT / 'pages').glob('page-*.png'))
    assert len(images) == len(reader.pages)
    primary = json.loads((ROOT / 'research/manifests/multimodal-instruction-obelics-primary-v1.json').read_text(encoding='utf-8'))
    normalized = lambda path: re.sub(r'\s+', '', path.read_text(encoding='utf-8'))
    duplicates = []
    for row in texts:
        path = ROOT / row['identity']['path']
        for previous in primary['texts']:
            other = ROOT / previous['identity']['path']
            if normalized(path) == normalized(other):
                image = images[row['page'] - 1]
                old_image = ROOT / primary['images'][previous['page'] - 1]['identity']['path']
                duplicates.append(dict(supplement_page=row['page'], primary_page=previous['page'],
                                       text_bytes_equal=path.read_bytes() == other.read_bytes(),
                                       whitespace_normalized_text_equal=True,
                                       rendered_png_bytes_equal=image.read_bytes() == old_image.read_bytes()))
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_rendered_not_read',
                   records=[record], pdf=helper.identity(OUT / 'supplement-neurips2023.pdf'), page_count=len(reader.pages),
                   texts=texts, images=[dict(page=i, identity=helper.identity(p), status='rendered_not_viewed') for i, p in enumerate(images, 1)],
                   duplicate_page_mapping=duplicates, renderer=renderer, dpi=150,
                   correction='Primary discovery regex only accepted double quotes and missed the actual single-quoted Supplemental href. Original acquisition record retained; this file uses HTML parsing.',
                   script=helper.identity(Path(__file__).resolve()), models_executed=False)
    helper.save(MANIFEST, (json.dumps(payload, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), pdf=payload['pdf'], pages=payload['page_count'], duplicates=duplicates)))


if __name__ == '__main__':
    main()
