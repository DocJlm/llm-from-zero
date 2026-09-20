from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1]
commit = 'e2e4333c955b829d0e6087d27ee435f55c80d3a5'
url = f'https://raw.githubusercontent.com/Dao-AILab/flash-attention/{commit}/flash_attn/ops/triton/cross_entropy.py'
path = root / '.references/olmo-family/flash-attention-v2.5.9.post1-cross-entropy.py'
assert not path.exists()
with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero source audit'}), timeout=45) as response:
    data = response.read()
path.write_bytes(data)
record = dict(url=url, commit=commit, tag='v2.5.9.post1', sha256=sha256(data).hexdigest(),
              path=str(path.relative_to(root)), bytes=len(data), lines=len(data.splitlines()),
              acquired_utc=datetime.now(timezone.utc).isoformat(), reading_status='acquired_not_read')
with (root / 'research/manifests/olmo-loss-evidence.json').open('x', encoding='utf-8') as output:
    json.dump(record, output, ensure_ascii=False, indent=2)
print(json.dumps(record, ensure_ascii=False))
