"""Acquire a fixed paper; acquisition is explicitly not a reading record."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import urllib.error
import urllib.request
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/linear-state/linear-transformers-v3'
URL = 'https://arxiv.org/pdf/2006.16236v3'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / 'source.pdf'
    if target.exists():
        body = target.read_bytes()
    else:
        request = urllib.request.Request(URL, headers={'User-Agent': 'llm-from-zero-research/1.0'})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            if error.code != 406:
                raise
            body = subprocess.run(
                ['curl.exe' if os.name == 'nt' else 'curl', '-L', '--fail', '--max-time', '45',
                 '-A', 'Mozilla/5.0', URL], capture_output=True, check=True, timeout=50,
            ).stdout
        if not body.startswith(b'%PDF-'):
            raise ValueError('Response is not a PDF')
        with target.open('xb') as stream:
            stream.write(body)
    if not body.startswith(b'%PDF-'):
        raise ValueError('Existing source is not a PDF')
    reader = PdfReader(target)
    images = pdfium.PdfDocument(target)
    files = []
    for number, page in enumerate(reader.pages, 1):
        text_file = OUT / f'page-{number:03}.txt'
        image_file = OUT / f'page-{number:03}.png'
        if not text_file.exists():
            text_file.write_text(page.extract_text(extraction_mode='layout'), encoding='utf-8')
        if not image_file.exists():
            images[number - 1].render(scale=1.6).to_pil().save(image_file)
        files.extend([text_file, image_file])
    record = {
        'url': URL, 'version': 'arXiv:2006.16236v3', 'date': '2026-09-20',
        'status': 'acquired_not_read', 'pages': len(reader.pages),
        'files': [{'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size,
                   'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [target, *files]],
    }
    manifest = ROOT / 'research/manifests/linear-state-acquisition.json'
    with manifest.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
    print(json.dumps({'pages': record['pages'], 'pdf_sha256': record['files'][0]['sha256']}, indent=2))

if __name__ == '__main__':
    main()
