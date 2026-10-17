"""Acquire fixed publication PDFs for VQ representation reading, not model assets."""
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-latent-image/vq-primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-latent-image-vq-primary-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m = dict(started_at=datetime.now(timezone.utc).isoformat(), scope='Publication acquisition and page extraction/rendering only; actual reading is recorded separately', files=[], derived=[], page_counts={}, failures=[], complete=False, model_assets_downloaded=False)


def ident(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def save():
    MANIFEST.write_bytes((json.dumps(m, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


urls = [
 ('vqvae-nips2017.html', 'https://papers.nips.cc/paper_files/paper/2017/hash/7a98af17e63a0ac09ce2e96d03992fbc-Abstract.html'),
 ('vqgan-cvpr2021.html', 'https://openaccess.thecvf.com/content/CVPR2021/html/Esser_Taming_Transformers_for_High-Resolution_Image_Synthesis_CVPR_2021_paper.html'),
 ('vqvae-nips2017.pdf', 'https://papers.nips.cc/paper_files/paper/2017/file/7a98af17e63a0ac09ce2e96d03992fbc-Paper.pdf'),
 ('vqgan-cvpr2021.pdf', 'https://openaccess.thecvf.com/content/CVPR2021/papers/Esser_Taming_Transformers_for_High-Resolution_Image_Synthesis_CVPR_2021_paper.pdf'),
 ('vqgan-cvpr2021-supp.pdf', 'https://openaccess.thecvf.com/content/CVPR2021/supplemental/Esser_Taming_Transformers_for_CVPR_2021_supplemental.pdf'),
]
for name, url in urls:
    try:
        with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-reading/1.0'}), timeout=60) as r:
            data = r.read(100000001); final = r.url; mime = r.headers.get('Content-Type')
        assert len(data) <= 100000000
        p = OUT / name; p.write_bytes(data)
        m['files'].append(dict(**ident(p), url=url, final_url=final, mime=mime, reading_state='acquired_not_read'))
        save(); print(json.dumps(dict(file=name, bytes=len(data))), flush=True)
        if p.suffix != '.pdf':
            continue
        assert data.startswith(b'%PDF-')
        doc = fitz.open(p); folder = OUT / p.stem; folder.mkdir()
        subprocess.run(['pdftotext', '-enc', 'UTF-8', '-layout', str(p), str(folder / 'all.txt')], check=True)
        pages = (folder / 'all.txt').read_text(encoding='utf-8').split('\f')
        assert len(pages) == len(doc) + 1 and not pages[-1].strip()
        for i, page in enumerate(doc, 1):
            (folder / f'page-{i:02}.txt').write_bytes(pages[i-1].encode('utf-8'))
            page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).save(folder / f'page-{i:02}.png')
        m['page_counts'][p.stem] = len(doc)
        m['derived'] += [ident(f) for f in sorted(folder.iterdir())]
        save(); print(json.dumps(dict(rendered=p.stem, pages=len(doc), reading_claim=False)), flush=True)
    except Exception as exc:
        m['failures'].append(dict(file=name, url=url, error=repr(exc))); save(); raise
m['complete'] = True; m['finished_at'] = datetime.now(timezone.utc).isoformat(); save()
print(json.dumps(dict(complete=True, pages=m['page_counts'], reading_claim=False)))
