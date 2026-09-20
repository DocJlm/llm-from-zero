"""Record the successful Git fallback and fixed source identities; no downloads/run."""
from pathlib import Path
import ast
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / '.references/merging-primary/task-arithmetic-code/repository'
OUT = ROOT / 'research/manifests/task-arithmetic-primary-code.json'
EXPECTED = '826a64c67082fab0f40628233287948f0f8d7fa3'

def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args], text=True).strip()

assert git('rev-parse', 'HEAD') == EXPECTED
assert not git('status', '--porcelain'), 'source checkout changed'
unread = {'.gitignore', 'img/task_vectors.png', 'src/datasets/cifar10.py',
          'src/datasets/cifar100.py', 'src/datasets/stl10.py'}
records = []
for name in git('ls-files').splitlines():
    path = REPO / name
    data = path.read_bytes()
    item = {'repo_path': name, 'path': path.relative_to(ROOT).as_posix(),
            'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'reading': 'not_read_not_needed_for_main_eight_tasks' if name in unread else 'full_text_read'}
    if path.suffix != '.png':
        source = data.decode('utf-8')
        item['lines'] = len(source.splitlines())
        if name not in unread:
            item['read_lines'] = [1, item['lines']]
        if path.suffix == '.py':
            item['definitions'] = [{'name': node.name, 'start': node.lineno, 'end': node.end_lineno}
                for node in ast.walk(ast.parse(source)) if isinstance(node, (ast.ClassDef, ast.FunctionDef))]
    records.append(item)
result = {'schema': 'task-arithmetic-code-source-v1', 'official_url': 'https://github.com/mlfoundations/task_vectors',
    'official_link_evidence': 'paper v3 p2 footnote2 and repository README title/authors',
    'commit': EXPECTED, 'commit_date': git('show', '-s', '--format=%cI', 'HEAD'),
    'acquisition': {'first_attempt': 'GitHub unauthenticated REST commits/main returned HTTP403 rate limit; no files obtained by that script',
        'successful_fallback': 'git clone --depth 1 https://github.com/mlfoundations/task_vectors.git .references/merging-primary/task-arithmetic-code/repository',
        'scope': '26 tracked files, including one repository illustration; no datasets/model weights; no dependency install'},
    'full_text_read_files': sum(i['reading'] == 'full_text_read' for i in records),
    'full_text_read_lines': sum(i.get('lines', 0) for i in records if i['reading'] == 'full_text_read'),
    'tracked_files': records}
with OUT.open('x', encoding='utf-8', newline='\n') as stream:
    json.dump(result, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps({k: result[k] for k in ['commit', 'commit_date', 'full_text_read_files', 'full_text_read_lines']}, ensure_ascii=False))
