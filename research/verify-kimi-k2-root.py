"""Root review: verify the frozen bounded research pack and rerun CPU algebra."""
from pathlib import Path
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parents[1]
manifest = ROOT / 'research/manifests/kimi-k2-freeze.json'
assert hashlib.sha256(manifest.read_bytes()).hexdigest() == 'e2e840e7c41ecbdd98d61c8bb573119e57d496533ee92ec79a15fbdb7dcdc2ee'
data = json.loads(manifest.read_text(encoding='utf-8'))
counts = {}
for group, rows in data.items():
    if isinstance(rows, list) and rows and isinstance(rows[0], dict) and 'path' in rows[0]:
        for row in rows:
            raw = (ROOT / row['path']).read_bytes()
            assert len(raw) == row['bytes'], row['path']
            assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
        counts[group] = len(rows)
actual = runpy.run_path(str(ROOT / 'research/reading/kimi-k2-evidence.py'))['run']()
saved = json.loads((ROOT / 'research/reading/kimi-k2-evidence.json').read_text(encoding='utf-8'))
assert actual == saved
assert actual['checks_passed'] == 36
print(json.dumps({'frozen_files': counts, 'cpu_checks': actual['checks_passed'], 'equals_saved_result': True}))
