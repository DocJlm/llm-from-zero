"""Acquire pinned DiT execution dependencies, never weights or training data."""
from pathlib import Path
import hashlib
import json
import urllib.request
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.references/multimodal-dit/primary-v1'
COMMIT = 'ed81ce2229091fd4ecc9a223645f95cf379d582b'
tree = json.loads((CACHE / 'tree.json').read_text(encoding='utf-8'))
entries = {x['path']: x for x in tree['tree'] if x['type'] == 'blob'}
paths = ['diffusion/__init__.py', 'diffusion/diffusion_utils.py',
         'diffusion/gaussian_diffusion.py', 'diffusion/respace.py', 'run_DiT.ipynb']
report = {'commit': COMMIT, 'scope': 'acquisition only; not read or executed',
          'started_at': datetime.now(timezone.utc).isoformat(), 'files': [], 'failures': []}
out = ROOT / 'research/manifests/multimodal-dit-execution-v1.json'
assert not out.exists(), 'Do not overwrite the acquisition receipt'
for rel in paths:
    url = f'https://raw.githubusercontent.com/facebookresearch/DiT/{COMMIT}/{rel}'
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(100_001)
        assert len(data) <= 100_000
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        assert blob == entries[rel]['sha']
        dest = CACHE / 'repo' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        assert not dest.exists(), 'Existing snapshot must not be overwritten'
        dest.write_bytes(data)
        report['files'].append({'path': dest.relative_to(ROOT).as_posix(), 'url': url,
                                'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                                'git_blob': blob, 'reading_state': 'acquired_not_read'})
        print(json.dumps({'file': rel, 'bytes': len(data)}, ensure_ascii=False), flush=True)
    except Exception as exc:
        report['failures'].append({'path': rel, 'error': repr(exc)})
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
report['complete'] = not report['failures'] and len(report['files']) == len(paths)
report['completed_at'] = datetime.now(timezone.utc).isoformat()
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'complete': report['complete'], 'files': len(report['files'])}), flush=True)
