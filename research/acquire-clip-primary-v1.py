"""Preserve the official ICML CLIP paper, supplement and historical inference code.

Acquisition, extraction and rendering are not reading. No model weights or code run.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from urllib.request import Request, urlopen

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-clip/primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-clip-primary-v1.json'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != raw:
            raise RuntimeError('preserve differing existing file: ' + str(path))
    else:
        with path.open('xb') as stream:
            stream.write(raw)


def fetch(url, path):
    sidecar = path.with_name(path.name + '.request.json')
    if path.exists() and sidecar.exists():
        return path.read_bytes(), json.loads(sidecar.read_text(encoding='utf-8'))
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reading/1.0'}), timeout=45) as response:
        raw = response.read(30_000_001)
        if len(raw) > 30_000_000:
            raise RuntimeError('source byte limit')
        record = dict(url=url, effective_url=response.url, http_status=response.status,
                      acquired_utc=datetime.now(timezone.utc).isoformat())
    save(path, raw)
    record.update(identity=identity(path), reading_status='acquired_not_read')
    save(sidecar, (json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode())
    return raw, record


def main():
    if MANIFEST.exists():
        raise RuntimeError('manifest already exists')
    records = []
    _, meta = fetch('https://proceedings.mlr.press/v139/radford21a.html', OUT/'publication.html')
    records.append(meta)
    papers = []
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise RuntimeError('Poppler unavailable')
    for name, suffix, expected in [('main', '', 16), ('supplement', '-supp', 25)]:
        path = OUT / f'{name}.pdf'
        raw, meta = fetch(f'https://proceedings.mlr.press/v139/radford21a/radford21a{suffix}.pdf', path)
        records.append(meta)
        if not raw.startswith(b'%PDF-'):
            raise RuntimeError('not a PDF')
        reader = PdfReader(path)
        if len(reader.pages) != expected:
            raise RuntimeError('unexpected page count')
        texts = []
        for i, page in enumerate(reader.pages, 1):
            text = page.extract_text(extraction_mode='layout')
            dest = OUT / name / 'text' / f'page-{i:02}.txt'
            save(dest, (text + '\n').encode('utf-8'))
            texts.append(dict(page=i, identity=identity(dest), status='extracted_not_read'))
        images_dir = OUT / name / 'pages'
        images_dir.mkdir(parents=True, exist_ok=True)
        images = sorted(images_dir.glob('page-*.png'))
        if len(images) != expected:
            result = subprocess.run([renderer, '-r', '130', '-png', str(path), str(images_dir/'page')], capture_output=True, check=True)
            save(OUT/name/'render.stderr.txt', result.stderr)
        images = sorted(images_dir.glob('page-*.png'))
        if len(images) != expected:
            raise RuntimeError('render incomplete')
        papers.append(dict(name=name,pdf=identity(path),pages=expected,texts=texts,
                           images=[dict(page=i,identity=identity(p),status='rendered_not_viewed') for i,p in enumerate(images,1)]))
    raw, meta = fetch('https://api.github.com/repos/openai/CLIP/commits?until=2021-07-25T00%3A00%3A00Z&per_page=1', OUT/'historical-commit.json')
    records.append(meta)
    commit = json.loads(raw)[0]['sha']
    code_files = ['README.md', 'model-card.md', 'LICENSE', 'requirements.txt', 'setup.py',
                  'clip/model.py', 'clip/clip.py', 'clip/simple_tokenizer.py']
    for file in code_files:
        _, meta = fetch(f'https://raw.githubusercontent.com/openai/CLIP/{commit}/{file}', OUT/'code'/file)
        records.append(meta)
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_rendered_not_read',
                  publication='PMLR139 radford21a 2021 main and supplementary PDFs', records=records, papers=papers,
                  code_commit=commit, code_selection='last openai/CLIP repository commit before 2021-07-25T00:00:00Z; historical inference reference, not exact training-code provenance',
                  code_files=code_files, model_weights_downloaded=False, upstream_code_executed=False, renderer=renderer)
    save(MANIFEST, (json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(dict(manifest=identity(MANIFEST),papers=[dict(name=p['name'],pdf=p['pdf'],pages=p['pages']) for p in papers],code_commit=commit),ensure_ascii=False))


if __name__ == '__main__':
    main()
