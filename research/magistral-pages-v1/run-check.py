"""Record a bounded summary; keep long command logs in the ignored QA directory."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOGS = ROOT / '.references' / HERE.name
LOGS.mkdir(parents=True, exist_ok=True)
check = sys.argv[1]
commands = {
    'build': ['node', '--max-old-space-size=8192', 'node_modules/vitepress/bin/vitepress.js', 'build', 'docs'],
    'tests': ['node', '--test', *[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests').glob('*.test.mjs'))]],
}
command = commands[check]
log_path = LOGS / (check + '.log')
started = datetime.datetime.now(datetime.timezone.utc)
clock = time.monotonic()
with log_path.open('wb') as stream:
    result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
log = log_path.read_bytes()
record = {
    'command': ' '.join(command[:4]) if check == 'build' else 'node --test tests/*.test.mjs',
    'started_utc': started.isoformat(),
    'elapsed_seconds': round(time.monotonic() - clock, 3),
    'exit_code': result.returncode,
    'log_sha256': hashlib.sha256(log).hexdigest(),
    'tail': log.decode('utf-8', errors='replace').splitlines()[-10:],
}
(HERE / (check + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(record, ensure_ascii=False))
sys.exit(result.returncode)
