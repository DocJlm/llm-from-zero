"""Pin DrVideo primary papers and adopted source; acquisition does not imply reading."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from urllib.parse import urljoin
from datetime import datetime, timezone
import hashlib
import json
import re
import shutil
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video/drvideo-primary-v1'
OUT = ROOT / 'research/manifests/multimodal-video-drvideo-primary-v1.json'
LANDING = 'https://openaccess.thecvf.com/content/CVPR2025/html/Ma_DrVideo_Document_Retrieval_Based_Long_Video_Understanding_CVPR_2025_paper.html'
REVISION = '986d232133e9717a547905d32198f552ce202b5e'
FILES = ['README.md', 'main.py', 'dataset.py', 'model.py', 'prompts.py', 'util.py', 'eval.py', 'requirements.txt', 'models/blip2_model.py', 'models/gpt_model.py', 'models/__init__.py', 'utils/utils.py']


def identity(path):
    b = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists():
        raise SystemExit('Do not overwrite the first acquisition receipt.')
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise SystemExit('Existing Poppler required; no installation.')
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    record = {'title': 'DrVideo: Document Retrieval Based Long Video Understanding',
              'venue': 'CVPR2025', 'repository': 'Upper9527/DrVideo', 'revision': REVISION,
              'acquired_at': datetime.now(timezone.utc).isoformat(), 'complete': False,
              'reading_state': 'not_read', 'assets': [], 'papers': [], 'source_files': [],
              'no_dataset_pickle_video_weights_or_pyc': True}

    def acquire(path, url):
        previous = path.exists()
        if not previous:
            path.parent.mkdir(parents=True, exist_ok=True)
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=40) as response:
                data = response.read()
            if path.suffix == '.pdf' and not data.startswith(b'%PDF-'):
                raise ValueError('Expected PDF')
            path.write_bytes(data)
        record['assets'].append({**identity(path), 'url': url, 'preexisting_intake': previous})

    try:
        acquire(DEST / 'landing.html', LANDING)
        links = re.findall(r'href=["\x27]([^"\x27]+)', (DEST / 'landing.html').read_text(encoding='utf-8'))
        for label, part in [('main', '/papers/'), ('supplement', '/supplemental/')]:
            urls = [urljoin(LANDING, u) for u in links if part in u and u.endswith('.pdf')]
            assert len(urls) == 1
            pdf = DEST / f'{label}.pdf'
            acquire(pdf, urls[0])
            with fitz.open(pdf) as doc:
                entry = {'label': label, 'pages': len(doc), 'url': urls[0], 'pdf_metadata': doc.metadata}
                record['papers'].append(entry)
                for n, page in enumerate(doc, 1):
                    path = DEST / 'text' / f'{label}-{n:02d}.txt'
                    path.parent.mkdir(exist_ok=True)
                    with path.open('xb') as f:
                        f.write(page.get_text('text').encode('utf-8'))
                    record['assets'].append({**identity(path), 'kind': 'text', 'part': label, 'page': n})
            (DEST / 'pages').mkdir(exist_ok=True)
            argv = [renderer, '-png', '-r', '144', str(pdf), str(DEST / 'pages' / label)]
            run = subprocess.run(argv, capture_output=True)
            entry['render_command'] = argv
            entry['render_exit'] = run.returncode
            for kind, data in [('stdout', run.stdout), ('stderr', run.stderr)]:
                path = DEST / f'{label}.render.{kind}'
                with path.open('xb') as f:
                    f.write(data)
                record['assets'].append(identity(path))
            run.check_returncode()
            images = sorted((DEST / 'pages').glob(f'{label}-*.png'), key=lambda p: int(p.stem.split('-')[-1]))
            assert len(images) == entry['pages']
            for n, path in enumerate(images, 1):
                record['assets'].append({**identity(path), 'kind': 'image', 'part': label, 'page': n})
        api = 'https://api.github.com/repos/Upper9527/DrVideo'
        acquire(DEST / 'repository.json', api)
        acquire(DEST / 'commit.json', f'{api}/commits/{REVISION}')
        acquire(DEST / 'tree.json', f'{api}/git/trees/{REVISION}?recursive=1')
        assert json.loads((DEST / 'commit.json').read_text(encoding='utf-8'))['sha'] == REVISION
        tree = json.loads((DEST / 'tree.json').read_text(encoding='utf-8'))
        assert not tree['truncated']
        blobs = {a['path']: a for a in tree['tree'] if a['type'] == 'blob'}
        record['unacquired_files'] = sorted(set(blobs) - set(FILES))
        for name in FILES:
            path = DEST / 'source' / name
            acquire(path, f'https://raw.githubusercontent.com/Upper9527/DrVideo/{REVISION}/{name}')
            b = path.read_bytes()
            sha = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
            assert sha == blobs[name]['sha'] and len(b) == blobs[name]['size']
            record['source_files'].append({**identity(path), 'git_blob_sha1': sha,
                                            'lines': len(b.decode('utf-8').splitlines())})
        record['complete'] = True
    except Exception as exc:
        record['error'] = repr(exc)
        raise
    finally:
        OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps({'papers': [(p['label'], p['pages']) for p in record['papers']],
                      'assets': len(record['assets']), 'source_lines': sum(p['lines'] for p in record['source_files']),
                      'read': False}))


if __name__ == '__main__':
    main()
