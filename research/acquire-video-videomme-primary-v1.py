"""Acquire pinned Video-MME papers and linked evaluation helpers; not a read log."""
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
CACHE = ROOT / '.references/multimodal-video'
PAPER = CACHE / 'videomme-paper-v1'
CODE = CACHE / 'videomme-code-v1'
OUT = ROOT / 'research/manifests/multimodal-video-videomme-primary-v1.json'
LANDING = ('https://openaccess.thecvf.com/content/CVPR2025/html/'
           'Fu_Video-MME_The_First-Ever_Comprehensive_Evaluation_Benchmark_of_Multi-modal_LLMs_in_CVPR_2025_paper.html')
REPOS = [('', 'MME-Benchmarks/Video-MME',
          '06c2315b892f88578f81d73205d07cf576f292b9',
          ['README.md', 'evaluation/output_test_template.json']),
         ('parser', 'thanku-all/parse_answer',
          'afd52cfe3dde5b3685e0d4f760c10c756860c758',
          ['README.md', 'eval_your_results.py']),
         ('slicer', 'look4u-ok/video-slicer',
          'aff7000a2abd9e8a4fe2d345f0595c80cb236fde',
          ['README.md', 'slice_and_extract.py'])]


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def main():
    if OUT.exists():
        raise SystemExit('Preserve the first acquisition receipt; inspect it before retrying.')
    renderer = shutil.which('pdftoppm')
    if not renderer:
        raise SystemExit('Existing Poppler required; nothing will be installed.')
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    record = {'acquired_at': datetime.now(timezone.utc).isoformat(),
              'scope': 'CVPR 2025 Video-MME, not Video-MME-v2',
              'reading_state': 'not_read', 'complete': False, 'assets': [],
              'papers': [], 'repositories': [], 'renderer': renderer, 'dpi': 144,
              'no_video_dataset_or_weights': True}

    def acquire(path, url, pdf=False):
        preexisting = path.exists()
        if not preexisting:
            path.parent.mkdir(parents=True, exist_ok=True)
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=40) as response:
                data = response.read()
            if pdf and not data.startswith(b'%PDF-'):
                raise ValueError('Expected PDF bytes')
            path.write_bytes(data)
        record['assets'].append({**identity(path), 'url': url, 'preexisting_intake': preexisting})

    try:
        acquire(PAPER / 'cvf-landing.html', LANDING)
        links = re.findall(r'href="([^"]+)"', (PAPER / 'cvf-landing.html').read_text(encoding='utf-8'))
        for label, part in [('main', '/papers/'), ('supplement', '/supplemental/')]:
            selected = [urljoin(LANDING, link) for link in links if part in link and link.endswith('.pdf')]
            assert len(selected) == 1
            pdf = PAPER / f'{label}.pdf'
            acquire(pdf, selected[0], pdf=True)
            with fitz.open(pdf) as doc:
                item = {'label': label, 'url': selected[0], 'pages': len(doc), 'metadata': doc.metadata}
                record['papers'].append(item)
                for number, page in enumerate(doc, 1):
                    path = PAPER / 'text' / f'{label}-{number:02d}.txt'
                    if path.exists():
                        raise FileExistsError(path)
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(page.get_text('text').encode('utf-8'))
                    record['assets'].append({**identity(path), 'kind': 'text', 'paper': label, 'page': number})
            pages = PAPER / 'pages'
            pages.mkdir(exist_ok=True)
            argv = [renderer, '-png', '-r', '144', str(pdf), str(pages / label)]
            result = subprocess.run(argv, capture_output=True)
            item['render_command'] = argv
            item['render_exit'] = result.returncode
            for suffix, data in [('stdout', result.stdout), ('stderr', result.stderr)]:
                path = PAPER / f'{label}.render.{suffix}'
                path.write_bytes(data)
                record['assets'].append(identity(path))
            result.check_returncode()
            images = sorted(pages.glob(f'{label}-*.png'), key=lambda p: int(p.stem.split('-')[-1]))
            assert len(images) == item['pages']
            for number, path in enumerate(images, 1):
                record['assets'].append({**identity(path), 'kind': 'image', 'paper': label, 'page': number})
        for subdir, repo, revision, files in REPOS:
            folder = CODE / subdir
            acquire(folder / 'commit.json', f'https://api.github.com/repos/{repo}/commits/{revision}')
            acquire(folder / 'tree.json', f'https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1')
            commit = json.loads((folder / 'commit.json').read_text(encoding='utf-8'))
            tree = json.loads((folder / 'tree.json').read_text(encoding='utf-8'))
            assert commit['sha'] == revision and not tree['truncated']
            blobs = {item['path']: item for item in tree['tree'] if item['type'] == 'blob'}
            entry = {'repository': repo, 'revision': revision, 'files': [],
                     'unacquired_files': sorted(set(blobs) - set(files))}
            for filename in files:
                path = folder / 'source' / filename
                acquire(path, f'https://raw.githubusercontent.com/{repo}/{revision}/{filename}')
                data = path.read_bytes()
                blob_sha = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
                assert blob_sha == blobs[filename]['sha'] and len(data) == blobs[filename]['size']
                entry['files'].append({**identity(path), 'git_blob_sha1': blob_sha,
                                       'lines': len(data.decode('utf-8').splitlines())})
            record['repositories'].append(entry)
        record['complete'] = True
    except Exception as exc:
        record['error'] = repr(exc)
        raise
    finally:
        OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps({'pages': [(p['label'], p['pages']) for p in record['papers']],
                      'assets': len(record['assets']), 'source_files': 6, 'read': False}))


if __name__ == '__main__':
    main()
