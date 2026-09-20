"""Run the six Python blocks in the integrated reader pages, then check quotes."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
pages = ROOT / 'docs/zh-cn/course/07-first-training'
results = []
for page in sorted(pages.glob('*.md')):
    text = page.read_text(encoding='utf-8')
    assert text.count('<details>') == text.count('</details>') == 6
    for index, source in enumerate(re.findall(r'```python\n(.*?)\n```', text, re.S), 1):
        process = subprocess.run([sys.executable, '-X', 'utf8', '-c', source], cwd=ROOT,
                                 capture_output=True, text=True, encoding='utf-8', check=True)
        results.append({'page': page.relative_to(ROOT).as_posix(), 'block': index,
                        'page_sha256': hashlib.sha256(page.read_bytes()).hexdigest(),
                        'stdout': process.stdout, 'stderr': process.stderr})
assert len(results) == 6
report = json.loads((ROOT / 'labs/30-first-lm-training/outputs/formal-20260920/report.json').read_text(encoding='utf-8'))
chapter = (pages / 'reading-training-results.md').read_text(encoding='utf-8')
for sample in report['initial_generation'] + report['selected']['generation'] + report['last_generation']:
    assert '\n' + sample['text'] + '\n' in chapter
out = ROOT / 'research/first-lm-training-published-snippets.json'
out.write_text(json.dumps({'blocks': results, 'exact_generated_quotes': 6}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('PASS: six integrated Python blocks and six exact actual-generation quotations.')
