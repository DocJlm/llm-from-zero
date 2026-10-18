"""Acquire the fixed VDM v2 paper; downloading/rendering grants no reading credit."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video-generation/vdm-v2'
MANIFEST = ROOT / 'research/manifests/multimodal-video-generation-vdm-v1.json'
URL = 'https://arxiv.org/pdf/2204.03458v2'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not DEST.exists() and not MANIFEST.exists(), 'Inspect previous acquisition before retry.'
    text_tool = shutil.which('pdftotext')
    assert text_tool, 'Existing Poppler pdftotext required.'
    DEST.mkdir(parents=True)
    manifest = dict(title='Video Diffusion Models', revision='2204.03458v2',
                    published_revision_date='2022-06-22',
                    landing_page='https://arxiv.org/abs/2204.03458v2',
                    acquired_at=datetime.now(timezone.utc).isoformat(),
                    acquisition_state='started', reading_state='not_read',
                    web_attempt='web PDF fetch timed out; no paper text supplied by that attempt',
                    files=[], pages=[], failures=[], upstream_code_run=False,
                    weights_or_datasets_downloaded=False)

    def save():
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

    save()
    try:
        opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
        with opener.open(Request(URL, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=45) as response:
            data = response.read(40000001)
            final_url = response.url
        assert data.startswith(b'%PDF-') and len(data) <= 40000000
        pdf = DEST / 'paper.pdf'
        pdf.write_bytes(data)
        manifest['files'].append(dict(**identity(pdf), url=URL, final_url=final_url))
        save()
        all_text = DEST / 'all.txt'
        subprocess.run([text_tool, '-layout', '-enc', 'UTF-8', str(pdf), str(all_text)], check=True)
        text_pages = all_text.read_text(encoding='utf8').split('\f')
        with fitz.open(pdf) as document:
            assert len(text_pages) == len(document) + 1 and not text_pages[-1].strip()
            manifest['page_count'] = len(document)
            manifest['pdf_metadata'] = document.metadata
            for number, (page, content) in enumerate(zip(document, text_pages), 1):
                txt = DEST / f'page-{number:02d}.txt'
                png = DEST / f'page-{number:02d}.png'
                txt.write_text(content, encoding='utf8', newline='\n')
                page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).save(png)
                manifest['pages'].append(dict(page=number, text=identity(txt), image=identity(png), reading_state='not_read'))
        manifest['files'].append(identity(all_text))
        manifest['tools'] = dict(pdftotext=text_tool, renderer='PyMuPDF', scale=1.5)
        manifest['acquisition_state'] = 'complete'
    except Exception as exc:
        manifest['failures'].append(dict(error=repr(exc), time=datetime.now(timezone.utc).isoformat()))
        raise
    finally:
        save()
    print(json.dumps(dict(manifest=MANIFEST.relative_to(ROOT).as_posix(), pages=manifest['page_count'],
                          pdf=manifest['files'][0], reading_state='not_read'), ensure_ascii=False))


if __name__ == '__main__':
    main()
