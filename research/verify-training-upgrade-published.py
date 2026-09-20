"""Execute four independent Python blocks from the final site articles."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
results = []
with tempfile.TemporaryDirectory() as temporary:
    for name in ['designing-controlled-experiments.md', 'moving-training-to-gpu.md']:
        page = ROOT / 'docs/zh-cn/course/07-first-training' / name
        text = page.read_text(encoding='utf-8')
        for index, source in enumerate(re.findall(r'```python\s*\n(.*?)\n```', text, re.S), 1):
            file = Path(temporary) / f'{page.stem}-{index}.py'
            file.write_text(source, encoding='utf-8')
            result = subprocess.run([sys.executable, '-X', 'utf8', str(file)], cwd=ROOT, capture_output=True,
                                    text=True, encoding='utf-8', check=True)
            results.append({'page': name, 'block': index, 'stdout': result.stdout, 'stderr': result.stderr})
assert len(results) == 4
(ROOT / 'research/training-upgrade-published-snippets.json').write_text(
    json.dumps({'status': 'passed', 'executed_python_blocks': results, 'cuda_commands_executed': False},
               ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Four integrated Python blocks executed; conditional CUDA commands not executed.')
