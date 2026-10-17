"""Cache the versioned Qwen3-VL report. Acquisition never means reading."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video/qwen3vl-paper-v1'
OUT = ROOT / 'research/manifests/multimodal-video-qwen3vl-paper-v1.json'
LANDING = 'https://arxiv.org/abs/2511.21631v2'
PDF = 'https://arxiv.org/pdf/2511.21631v2'


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def main():
    if DEST.exists() or OUT.exists():
        raise SystemExit('Preserve existing acquisition and inspect its outcome.')
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise SystemExit('Existing Poppler required; this script installs nothing.')
    DEST.mkdir(parents=True)
    (DEST / 'text').mkdir()
    (DEST / 'pages').mkdir()
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    record = {'title': 'Qwen3-VL Technical Report', 'arxiv_version': '2511.21631v2',
              'landing_page': LANDING, 'pdf_url': PDF,
              'acquired_at': datetime.now(timezone.utc).isoformat(),
              'reading_state': 'not_read', 'complete': False, 'assets': [],
              'text_tool': 'PyMuPDF Page.get_text(text)', 'renderer': renderer, 'dpi': 144}
    try:
        for name, url in [('landing.html', LANDING), ('report.pdf', PDF)]:
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=40) as response:
                data = response.read()
                effective_url = response.url
            if name.endswith('.pdf') and not data.startswith(b'%PDF-'):
                raise ValueError('Expected PDF bytes')
            path = DEST / name
            path.write_bytes(data)
            record['assets'].append({**identity(path), 'url': url, 'effective_url': effective_url})
        with fitz.open(DEST / 'report.pdf') as doc:
            record['page_count'] = len(doc)
            record['pdf_metadata'] = doc.metadata
            for number, page in enumerate(doc, 1):
                path = DEST / 'text' / f'report-{number:02d}.txt'
                path.write_bytes(page.get_text('text').encode('utf-8'))
                record['assets'].append({**identity(path), 'page': number, 'kind': 'text'})
        argv = [renderer, '-png', '-r', '144', str(DEST / 'report.pdf'), str(DEST / 'pages' / 'report')]
        result = subprocess.run(argv, capture_output=True)
        record['render_command'] = argv
        record['render_returncode'] = result.returncode
        (DEST / 'render.stdout').write_bytes(result.stdout)
        (DEST / 'render.stderr').write_bytes(result.stderr)
        for name in ['render.stdout', 'render.stderr']:
            record['assets'].append(identity(DEST / name))
        result.check_returncode()
        images = sorted((DEST / 'pages').glob('report-*.png'), key=lambda p: int(p.stem.split('-')[-1]))
        assert len(images) == record['page_count']
        for number, image in enumerate(images, 1):
            record['assets'].append({**identity(image), 'page': number, 'kind': 'image'})
        record['complete'] = True
    except Exception as exc:
        record['error'] = repr(exc)
        raise
    finally:
        OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps({'pages': record['page_count'], 'assets': len(record['assets']),
                      'read': False, 'model_execution': False}))


if __name__ == '__main__':
    main()
