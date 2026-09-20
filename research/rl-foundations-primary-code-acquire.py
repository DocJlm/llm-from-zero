"""Download a bounded, commit-pinned teaching implementation, not a training run."""
from pathlib import Path
import hashlib, json, urllib.request
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
COMMIT = '038665d62d569055401d91856abb287263096178'
PATHS = ['spinup/algos/pytorch/ppo/ppo.py', 'spinup/algos/pytorch/ppo/core.py',
         'docs/algorithms/ppo.rst', 'docs/spinningup/rl_intro3.rst', 'LICENSE']
BASE = ROOT / '.references/rl-foundations-primary/spinningup'
items = []
for path in PATHS:
    target = BASE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    url = f'https://raw.githubusercontent.com/openai/spinningup/{COMMIT}/{path}'
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=45).read()
    with target.open('xb') as out:
        out.write(raw)
    items.append({'path': target.relative_to(ROOT).as_posix(), 'upstream_path': path, 'url':url,
                  'bytes':len(raw), 'lines':len(raw.splitlines()), 'sha256':hashlib.sha256(raw).hexdigest()})
manifest = {'status':'acquired_not_read', 'commit':COMMIT,
            'resolved_by':'git ls-remote https://github.com/openai/spinningup.git refs/heads/master',
            'retrieved_utc':datetime.now(timezone.utc).isoformat(), 'sources':items}
(ROOT/'research/manifests/rl-foundations-primary-spinningup.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n',encoding='utf8')
print(json.dumps(manifest,ensure_ascii=False))
