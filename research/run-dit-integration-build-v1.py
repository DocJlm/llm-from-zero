"""Capture compatibility build evidence for the existing site; candidate is not formal yet."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/playwright/dit1614'
REPORT = OUT / 'build-v1.json'
LOG = OUT / 'build-v1.log'
assert not REPORT.exists() and not LOG.exists()
paths = ['docs/.vitepress/theme/components/DiffusionTransformerLab.vue', 'docs/.vitepress/theme/utils/dit.mjs',
         'docs/.vitepress/theme/data/dit-examples.json', 'docs/.vitepress/theme/index.js']


def identities():
    rows = []
    for p in paths:
        b = (ROOT / p).read_bytes()
        rows.append({'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()})
    return rows


start = time.monotonic()
report = {'started_at': datetime.now(timezone.utc).isoformat(), 'sources': identities(),
          'command': 'npm run build', 'scope': 'existing site compatibility; not formal1614 page acceptance'}
with LOG.open('wb') as handle:
    process = subprocess.Popen(['cmd', '/d', '/c', 'npm run build'], cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    print(json.dumps({'build_pid': process.pid, 'log': str(LOG)}), flush=True)
    report['exit_code'] = process.wait()
report.update(finished_at=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-start,
              source_identities_unchanged=report['sources'] == identities(), log_sha256=hashlib.sha256(LOG.read_bytes()).hexdigest())
REPORT.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
print(json.dumps(report, ensure_ascii=False), flush=True)
raise SystemExit(report['exit_code'])
