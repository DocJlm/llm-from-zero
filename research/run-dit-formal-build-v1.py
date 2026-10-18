"""Build the integrated formal chapter and bind the exact source inputs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/playwright/dit1614-formal'
OUT.mkdir(parents=True, exist_ok=True)
REPORT = OUT / 'build.json'
LOG = OUT / 'build.log'
assert not REPORT.exists() and not LOG.exists()
paths = ['docs/zh-cn/course/16-multimodal/diffusion-transformer.md',
         'docs/zh-cn/course/16-multimodal/latent-image-generation.md', 'docs/.vitepress/theme/data/catalog.json',
         'docs/.vitepress/theme/components/DiffusionTransformerLab.vue', 'docs/.vitepress/theme/utils/dit.mjs',
         'docs/.vitepress/theme/data/dit-examples.json', 'docs/.vitepress/theme/index.js']


def identities():
    rows = []
    for p in paths:
        b = (ROOT / p).read_bytes()
        rows.append({'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()})
    return rows


start = time.monotonic()
report = {'started_at': datetime.now(timezone.utc).isoformat(), 'sources': identities(),
          'command': 'npm run build', 'scope': 'integrated formal1614 production build; no public deployment'}
with LOG.open('wb') as handle:
    process = subprocess.Popen(['cmd', '/d', '/c', 'npm run build'], cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    print(json.dumps({'build_pid': process.pid, 'log': str(LOG)}), flush=True)
    report['exit_code'] = process.wait()
report.update(finished_at=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-start,
              source_identities_unchanged=report['sources'] == identities(), log_sha256=hashlib.sha256(LOG.read_bytes()).hexdigest())
REPORT.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
print(json.dumps(report, ensure_ascii=False), flush=True)
raise SystemExit(report['exit_code'])
