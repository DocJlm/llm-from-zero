"""Acquire and render the fixed NeurIPS2023 OBELICS paper, without claiming reading."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.request import ProxyHandler, build_opener, install_opener

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-instruction/obelics-primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-instruction-obelics-primary-v1.json'
PUBLICATION = 'https://proceedings.neurips.cc/paper_files/paper/2023/hash/e2cfb719f58585f779d0a4f9f07bd618-Abstract-Datasets_and_Benchmarks.html'
PDF = 'https://proceedings.neurips.cc/paper_files/paper/2023/file/e2cfb719f58585f779d0a4f9f07bd618-Paper-Datasets_and_Benchmarks.pdf'


def main():
    assert not MANIFEST.exists()
    spec = importlib.util.spec_from_file_location('primary', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    install_opener(build_opener(ProxyHandler({'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'})))
    html, publication = helper.fetch(PUBLICATION, OUT / 'publication.html')
    raw, pdf_record = helper.fetch(PDF, OUT / 'paper-neurips2023.pdf')
    assert raw.startswith(b'%PDF-')
    reader = PdfReader(OUT / 'paper-neurips2023.pdf')
    assert len(reader.pages) == 20
    texts = []
    for number, page in enumerate(reader.pages, 1):
        destination = OUT / 'text' / f'page-{number:02}.txt'
        helper.save(destination, (page.extract_text(extraction_mode='layout') + '\n').encode('utf-8'))
        texts.append(dict(page=number, identity=helper.identity(destination), status='extracted_not_read'))
    renderer = shutil.which('pdftoppm')
    assert renderer
    (OUT / 'pages').mkdir(exist_ok=True)
    images = sorted((OUT / 'pages').glob('page-*.png'))
    if len(images) != 20:
        process = subprocess.run([renderer, '-r', '150', '-png', str(OUT / 'paper-neurips2023.pdf'), str(OUT / 'pages/page')],
                                 capture_output=True, check=True)
        helper.save(OUT / 'render.stderr.txt', process.stderr)
    images = sorted((OUT / 'pages').glob('page-*.png'))
    assert len(images) == 20
    supplemental = re.findall(r'href="([^"]+)"[^>]*>\s*Supplemental', html.decode('utf-8'))
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_extracted_rendered_not_read',
                   publication='OBELICS: An Open Web-Scale Filtered Dataset of Interleaved Image-Text Documents; NeurIPS2023 proceedings',
                   records=[publication, pdf_record], pdf=helper.identity(OUT / 'paper-neurips2023.pdf'), page_count=20,
                   texts=texts, images=[dict(page=i, identity=helper.identity(p), status='rendered_not_viewed') for i, p in enumerate(images, 1)],
                   renderer=renderer, dpi=150, supplemental_links_found=supplemental, supplemental_status='not_acquired_or_read',
                   script=helper.identity(Path(__file__).resolve()), weights_downloaded=0, dataset_rows_downloaded=0, models_executed=False)
    helper.save(MANIFEST, (json.dumps(payload, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), pdf=payload['pdf'], pages=20, supplemental=supplemental)))


if __name__ == '__main__':
    main()
