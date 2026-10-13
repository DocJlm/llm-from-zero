"""Acquire the fixed ICML2023 BLIP-2 paper; downloading is not reading."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.util
import json
import shutil
import subprocess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-blip2/primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-blip2-primary-v1.json'
PUBLICATION = 'https://proceedings.mlr.press/v202/li23q.html'
PDF = 'https://proceedings.mlr.press/v202/li23q/li23q.pdf'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    records = []
    for url, name in [(PUBLICATION, 'publication.html'), (PDF, 'paper-icml2023.pdf')]:
        _, record = helper.fetch(url, OUT / name)
        records.append(record)
    paper = OUT / 'paper-icml2023.pdf'
    assert paper.read_bytes().startswith(b'%PDF-')
    reader = PdfReader(paper)
    assert len(reader.pages) == 13
    texts = []
    for number, page in enumerate(reader.pages, 1):
        path = OUT / 'text' / f'page-{number:02}.txt'
        helper.save(path, (page.extract_text(extraction_mode='layout') + '\n').encode('utf-8'))
        texts.append(dict(page=number, identity=helper.identity(path), status='extracted_not_read'))
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise RuntimeError('Poppler required for page images')
    image_dir = OUT / 'pages'
    image_dir.mkdir(parents=True, exist_ok=True)
    images = sorted(image_dir.glob('page-*.png'))
    if len(images) != 13:
        process = subprocess.run([renderer, '-r', '150', '-png', str(paper), str(image_dir / 'page')], capture_output=True, check=True)
        helper.save(OUT / 'render.stderr.txt', process.stderr)
    images = sorted(image_dir.glob('page-*.png'))
    assert len(images) == 13
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  status='acquired_extracted_rendered_not_read',
                  publication='BLIP-2 ICML2023 PMLR202:19730-19742 fixed13page proceedings PDF',
                  version_boundary='BLIP-2 original framework; not InstructBLIP or later LAVIS variants',
                  records=records, pdf=helper.identity(paper), page_count=13, texts=texts,
                  images=[dict(page=n, identity=helper.identity(p), status='rendered_not_viewed') for n, p in enumerate(images, 1)],
                  renderer=renderer, dpi=150, code_acquired=False, weights_downloaded=False, models_executed=False)
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), paper=helper.identity(paper), pages=13), ensure_ascii=False))


if __name__ == '__main__':
    main()
