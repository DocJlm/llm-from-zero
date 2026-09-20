"""Freeze requested primary materials; downloading does not mark anything read."""
import hashlib
import io
import json
import subprocess
import urllib.request
import zipfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references' / 'selective-state'
COMMIT = '8ffd905c91d207f5c0cc84fc2a2fb748655094f0'


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-primary-research'})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    BASE.mkdir(parents=True, exist_ok=True)
    manifest = {'snapshot_date': '2026-09-20', 'download_is_not_reading': True,
                'papers': [], 'repository': {}}
    for name, version in [('mamba-v2', '2312.00752v2'), ('mamba2-v1', '2405.21060v1')]:
        folder = BASE / 'papers' / name
        folder.mkdir(parents=True, exist_ok=True)
        url = f'https://arxiv.org/pdf/{version}'
        raw = fetch(url)
        if not raw.startswith(b'%PDF'):
            raise ValueError('Not a PDF: ' + url)
        (folder / 'source.pdf').write_bytes(raw)
        meta = fetch(f'https://arxiv.org/abs/{version}')
        (folder / 'arxiv-metadata.html').write_bytes(meta)
        reader = PdfReader(io.BytesIO(raw))
        pages = []
        for index, page in enumerate(reader.pages, 1):
            text = page.extract_text(extraction_mode='layout')
            target = folder / f'page-{index:03d}.txt'
            target.write_text(text, encoding='utf-8')
            pages.append({'physical_page': index, 'text_sha256': sha(target.read_bytes()),
                          'text_chars': len(text), 'reading_status': 'not_yet_read'})
        manifest['papers'].append({'name': name, 'arxiv_version': version, 'pdf_url': url,
            'pdf_sha256': sha(raw), 'pdf_bytes': len(raw), 'physical_pages': len(reader.pages),
            'metadata_sha256': sha(meta), 'pages': pages})
        print(name, len(reader.pages), sha(raw), flush=True)
        subprocess.run(['pdftoppm', '-r', '95', '-png', str(folder / 'source.pdf'), str(folder / 'page')], check=True)
    archive_url = f'https://codeload.github.com/state-spaces/mamba/zip/{COMMIT}'
    raw = fetch(archive_url)
    repo = BASE / 'repos' / 'mamba' / COMMIT
    repo.mkdir(parents=True, exist_ok=True)
    files = []
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for item in archive.infolist():
            relative = Path(*Path(item.filename).parts[1:])
            if item.is_dir() or not relative.parts:
                continue
            target = (repo / relative).resolve()
            target.relative_to(repo.resolve())
            data = archive.read(item)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            files.append({'path': relative.as_posix(), 'sha256': sha(data), 'bytes': len(data)})
    manifest['repository'] = {'url': 'https://github.com/state-spaces/mamba',
        'selected_tag': 'v2.2.2', 'commit': COMMIT, 'archive_url': archive_url,
        'archive_sha256': sha(raw), 'selection_reason': 'Historical Mamba 1/2 release; not a claim of exact publication training code.',
        'files': files}
    out = ROOT / 'research/manifests/selective-state-sources.json'
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('manifest', out, 'repo files', len(files), flush=True)


if __name__ == '__main__':
    main()
