"""Record bounded official source identities, without importing upstream code."""
from pathlib import Path
import datetime, hashlib, json, re, urllib.request
ROOT = Path(__file__).resolve().parents[1]
COMMIT = '7ecc794703b2877f63226f2477a49b34f9b25163'
BASE = ROOT / '.references/testtime-primary/prm800k-public' / COMMIT
url = f'https://github.com/openai/prm800k/tree/{COMMIT}/prm800k/instructions'
target = BASE / 'instructions-directory.html'
if target.exists():
    raise FileExistsError(target)
with urllib.request.urlopen(url, timeout=30) as response:
    data = response.read(2_000_001)
if len(data) > 2_000_000:
    raise ValueError('metadata too large')
target.write_bytes(data)
inventory = sorted(set(re.findall(r'"path":"([^"\n]+)"', data.decode('utf-8'))))
rows = []
for relative in ['README.md', 'LICENSE', 'setup.py', 'prm800k/eval/eval.py', 'instructions-directory.html']:
    p = BASE / relative
    b = p.read_bytes()
    rows.append({'path': p.relative_to(ROOT).as_posix(),
                 'url': url if relative.endswith('.html') else f'https://raw.githubusercontent.com/openai/prm800k/{COMMIT}/{relative}',
                 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'lines': len(b.splitlines()),
                 'read_scope': 'embedded path inventory only' if relative.endswith('.html') else 'full file, numbered lines'})
result = {'commit': COMMIT, 'retrieved_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'scope': '4 small official files fully read; HTML only embedded directory inventory; no upstream execution',
          'directory_paths': inventory, 'sources': rows,
          'not_downloaded': ['instructions_phase_1.pdf', 'instructions_phase_2.pdf', 'LFS raw labels', 'MATH split data', 'scored-test-samples.jsonl', 'models'],
          'retrieval_issues': ['2 anonymous GitHub API requests rate-limited; no usable API result',
                               '2 web-tool fixed directory requests restricted; ordinary HTTPS later succeeded',
                               'one read-only remote HEAD query used; no project Git mutations']}
out = ROOT / 'research/reading/process-verifier-primary-code-sources.json'
if out.exists():
    raise FileExistsError(out)
out.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
print(json.dumps({'sources': len(rows), 'inventory': inventory, 'output': str(out)}, indent=2))
