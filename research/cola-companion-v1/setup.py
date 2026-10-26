"""Capture the teaching-stage boundary without changing previous evidence."""
from pathlib import Path
import hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent

def save(name, obj):
    with (D / name).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')

assert not subprocess.check_output(['git', 'diff', '--name-only'], cwd=R).strip()
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md',
            'research/implementation-log.md', 'research/model-source-inbox.json']:
    p = D / 'before' / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write((R / rel).read_bytes())

files = sorted((R / 'labs/52-diffusion-language').rglob('*'))
files += sorted((R / 'docs/zh-cn').rglob('*.md'))
rows = []
for p in files:
    if p.is_file() and '__pycache__' not in p.parts:
        b = p.read_bytes()
        rows.append({'path': p.relative_to(R).as_posix(), 'bytes': len(b),
                     'sha256': hashlib.sha256(b).hexdigest()})
save('before-lock.json', {'files': rows})
save('start.json', {'parent_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip(),
                   'goal': 'active', 'formal_content': 381, 'navigation': 7,
                   'source_manifest': 'research/manifests/cola-code-v1.json',
                   'new_full_reading_credit': 0, 'new_agents': 0})
print(json.dumps({'locked_files': len(rows), 'formal_markdown': 388}))
