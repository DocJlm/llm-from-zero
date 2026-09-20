"""Fetch explicitly named small official files; never execute upstream code."""
from pathlib import Path
import hashlib, json, sys, urllib.request
ROOT = Path(__file__).resolve().parents[1]
COMMIT = '7ecc794703b2877f63226f2477a49b34f9b25163'
BASE = ROOT / '.references/testtime-primary/prm800k-public' / COMMIT
rows = []
for relative in sys.argv[1:]:
    path = Path(relative)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError(relative)
    url = f'https://raw.githubusercontent.com/openai/prm800k/{COMMIT}/{path.as_posix()}'
    target = BASE / path
    if target.exists():
        raise FileExistsError(target)
    with urllib.request.urlopen(url, timeout=30) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError('small text files only')
    data.decode('utf-8')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    rows.append({'path': target.relative_to(ROOT).as_posix(), 'url': url,
                 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                 'lines': len(data.splitlines()), 'status': 'downloaded; not a reading claim'})
print(json.dumps({'commit': COMMIT, 'records': rows}, indent=2))
