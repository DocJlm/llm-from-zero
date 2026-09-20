"""Check the four standalone Python blocks in the integrated reader pages."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
expected = {
    'papers/gpt-2018.md': '0.313262 1.039721\n0.833122\n',
    'papers/gpt-2.md': '1 4.0\n2 2.0\n',
    'papers/gpt-3.md': '3.1428e+23\n3637.5\n',
    'labs/gpt-early.md': '124439808\n0.231787\n',
}
results = []
for name, answer in expected.items():
    path = root/'docs/zh-cn'/name
    text = path.read_text(encoding='utf-8')
    blocks = re.findall(r'```python\n(.*?)\n```', text, re.S)
    assert len(blocks) == 1
    run = subprocess.run([sys.executable, '-X', 'utf8', '-c', blocks[0]],
                         capture_output=True, text=True, encoding='utf-8', check=True)
    assert run.stdout == answer, (name, run.stdout)
    results.append({'page': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'stdout': run.stdout, 'success': True})
out = root/'research/reading/gpt-early-published-snippets.json'
out.write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('PASS: four integrated-page Python blocks, actual subprocess execution.')
