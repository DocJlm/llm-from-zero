"""Acquire the publisher's Flamingo paper and supplement; no reading inferred."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import importlib.util
import json
import shutil
import subprocess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-flamingo/primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-flamingo-primary-v1.json'
PUBLICATION = 'https://proceedings.neurips.cc/paper_files/paper/2022/hash/960a172bc7fbf0177ccccbb411a7d800-Abstract-Conference.html'
BASE = 'https://proceedings.neurips.cc/paper_files/paper/2022/file/960a172bc7fbf0177ccccbb411a7d800-'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)

    def fetch(url, path):
        sidecar = path.with_name(path.name + '.request.json')
        if path.exists() and sidecar.exists():
            return path.read_bytes(), json.loads(sidecar.read_text(encoding='utf-8'))
        with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reading/1.0'}), timeout=60) as response:
            raw = response.read(50_000_001)
            if len(raw) > 50_000_000:
                raise RuntimeError('public PDF exceeds task50MB limit')
            record = dict(url=url, effective_url=response.url, http_status=response.status,
                          acquired_utc=datetime.now(timezone.utc).isoformat())
        helper.save(path, raw)
        record.update(identity=helper.identity(path), reading_status='acquired_not_read')
        helper.save(sidecar, (json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        return raw, record

    records = []
    _, record = fetch(PUBLICATION, OUT / 'publication.html')
    records.append(record)
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise RuntimeError('Poppler required for page images')
    papers = []
    for name, suffix in [('main', 'Paper-Conference.pdf'), ('supplement', 'Supplemental-Conference.pdf')]:
        path = OUT / f'{name}.pdf'
        raw, record = fetch(BASE + suffix, path)
        records.append(record)
        assert raw.startswith(b'%PDF-')
        reader = PdfReader(path)
        page_count = len(reader.pages)
        assert 1 <= page_count <= 120
        print(json.dumps(dict(acquired=name, pdf=helper.identity(path), pages=page_count), ensure_ascii=False), flush=True)
        texts = []
        for number, page in enumerate(reader.pages, 1):
            dest = OUT / name / 'text' / f'page-{number:02}.txt'
            helper.save(dest, (page.extract_text(extraction_mode='layout') + '\n').encode('utf-8'))
            texts.append(dict(page=number, identity=helper.identity(dest), status='extracted_not_read'))
        image_dir = OUT / name / 'pages'
        image_dir.mkdir(parents=True, exist_ok=True)
        images = sorted(image_dir.glob('page-*.png'))
        if len(images) != page_count:
            process = subprocess.run([renderer, '-r', '150', '-png', str(path), str(image_dir / 'page')], capture_output=True, check=True)
            helper.save(OUT / name / 'render.stderr.txt', process.stderr)
        images = sorted(image_dir.glob('page-*.png'))
        assert len(images) == page_count
        papers.append(dict(name=name, pdf=helper.identity(path), page_count=page_count, texts=texts,
                           images=[dict(page=n, identity=helper.identity(p), status='rendered_not_viewed') for n, p in enumerate(images, 1)]))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_extracted_rendered_not_read',
                  publication='Flamingo NeurIPS2022 fixed publisher main and supplemental PDFs',
                  version_boundary='Original DeepMind Flamingo paper; not OpenFlamingo reproduction or later derivatives',
                  acquisition_note='web PDF fetch rejected sizes18.4MB/31.4MB; ordinary public publisher URL download with50MB task cap',
                  records=records, papers=papers, renderer=renderer, dpi=150,
                  code_acquired=False, weights_downloaded=False, models_executed=False)
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), papers=[dict(name=p['name'], pages=p['page_count']) for p in papers]), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
