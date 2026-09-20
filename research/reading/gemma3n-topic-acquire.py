"""Acquire fixed original mechanism papers into the assigned topic cache; not reading."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.references/google-primary/gemma3n-topic'
SPECS = [('matformer', '2310.07707v2'), ('altup', '2301.13310v2'), ('laurel', '2411.07501v4')]


def acquire(spec):
    name, version = spec
    directory = CACHE / f'{name}-{version}'
    directory.mkdir(parents=True, exist_ok=False)
    url = f'https://arxiv.org/pdf/{version}'
    with urlopen(Request(url, headers={'User-Agent':'llm-from-zero primary research'}), timeout=60) as response:
        blob = response.read()
    if not blob.startswith(b'%PDF-'):
        raise ValueError('Expected PDF')
    source = directory / 'source.pdf'
    source.write_bytes(blob)
    pdf = PdfReader(source)
    for number, page in enumerate(pdf.pages, 1):
        (directory / f'page-{number:03}.txt').write_text(page.extract_text() or '', encoding='utf-8')
    rendered = pdfium.PdfDocument(source)
    for number in range(len(rendered)):
        page = rendered[number]
        bitmap = page.render(scale=1.6)
        bitmap.to_pil().save(directory / f'page-{number+1:03}.png')
        bitmap.close(); page.close()
    rendered.close()
    return {'name':name,'version':version,'url':url,'path':source.relative_to(ROOT).as_posix(),
            'sha256':hashlib.sha256(blob).hexdigest(),'bytes':len(blob),'pages':len(pdf.pages),
            'date':'2026-09-20','state':'acquired_extracted_rendered_not_read',
            'metadata':{str(k):str(v) for k,v in (pdf.metadata or {}).items()}}


if __name__ == '__main__':
    output = ROOT / 'research/reading/gemma3n-topic-acquisition.json'
    if output.exists(): raise FileExistsError(output)
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(acquire, SPECS))
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(rows, ensure_ascii=False, indent=2))
