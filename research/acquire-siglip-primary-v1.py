"""Acquire the authors' fixed arXiv v4 paper; acquisition is not reading."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-siglip/primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-siglip-primary-v1.json'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('clip_acquire', ROOT/'research/acquire-clip-primary-v1.py')
    acquire = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acquire)
    records = []
    for url, filename in [
        ('https://arxiv.org/abs/2303.15343v4', 'arxiv-v4.html'),
        ('https://arxiv.org/pdf/2303.15343v4', 'paper-v4.pdf'),
    ]:
        _, record = acquire.fetch(url, OUT/filename)
        records.append(record)
    paper = OUT/'paper-v4.pdf'
    reader = PdfReader(paper)
    if len(reader.pages) != 17:
        raise RuntimeError('unexpected paper page count')
    texts = []
    for number, page in enumerate(reader.pages, 1):
        dest = OUT/'text'/f'page-{number:02}.txt'
        acquire.save(dest, (page.extract_text(extraction_mode='layout')+'\n').encode('utf-8'))
        texts.append(dict(page=number,identity=acquire.identity(dest)))
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise RuntimeError('Poppler missing')
    image_dir = OUT/'pages'
    image_dir.mkdir(parents=True, exist_ok=True)
    images = sorted(image_dir.glob('page-*.png'))
    if len(images) != 17:
        process = subprocess.run([renderer,'-r','150','-png',str(paper),str(image_dir/'page')],capture_output=True,check=True)
        acquire.save(OUT/'render.stderr.txt',process.stderr)
    images = sorted(image_dir.glob('page-*.png'))
    if len(images) != 17:
        raise RuntimeError('incomplete renders')
    manifest = dict(created_utc=datetime.now(timezone.utc).isoformat(),status='acquired_extracted_rendered_not_read',
                    version='arXiv2303.15343v4, 2023-09-27, authors fixed preprint including appendices',
                    version_reason='arXiv metadata records pseudocode fix in v2, t versus t-prime clarification in v3, added released-model results in v4',
                    cvf_access=dict(status='403 Forbidden in web tool',tool='turn669view0',
                                    url='https://openaccess.thecvf.com/content/ICCV2023/papers/Zhai_Sigmoid_Loss_for_Language_Image_Pre-Training_ICCV_2023_paper.pdf',
                                    claim='CVF paper was not acquired or compared bytewise; use accessible author preprint explicitly'),
                    records=records,pdf=acquire.identity(paper),page_count=17,texts=texts,
                    images=[dict(page=n,identity=acquire.identity(p)) for n,p in enumerate(images,1)],
                    renderer=renderer,dpi=150,code_acquired=False,models_executed=False)
    acquire.save(MANIFEST,(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(manifest=acquire.identity(MANIFEST),paper=acquire.identity(paper),pages=17),ensure_ascii=False))


if __name__ == '__main__':
    main()
