from pathlib import Path
import json, subprocess, hashlib
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
BASE = 'cdd6763f72cdc13732f2250a5c38d42fec6fac5c'
def git(*a):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *a], cwd=R)
assert git('rev-parse', 'HEAD').decode().strip() == BASE
assert not git('diff', 'HEAD', '--name-only').strip()
paths = ['HANDOFF.md', 'research/first-edition-remaining-20261021.md', 'research/implementation-log.md', 'research/model-source-inbox.json']
for rel in paths:
    p = D / 'before' / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write((R / rel).read_bytes())
indexes = []
for label, root in [('docs', 'docs/zh-cn'), ('lab154', 'labs/154-star-surface'), ('lab155', 'labs/155-doorway-world')]:
    b = git('ls-files', '-s', '-z', '--', root)
    (D / (label + '-index.bin')).write_bytes(b)
    indexes.append({'root': root, 'records': len(b.split(b'\0')) - 1, 'sha256': hashlib.sha256(b).hexdigest()})
(D / 'start.json').write_text(json.dumps({'parent_commit': BASE, 'previous_goal_turn': 'progress', 'goal_status': 'active',
    'date': '2026-10-27', 'formal_content': 405, 'navigation': 7, 'before_files': paths, 'protected_indexes': indexes,
    'scope': 'Pinned DA3 adopted coordinate, scale, model/output, and evaluation code; no full-repository reading claim.',
    'upstream_commit': '3d835ec1a5802d64a8b8b15f817a1ab54809bfe4', 'new_agents': 0, 'public_release': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
(D / 'run-command.py').write_bytes((R / 'research/seed-spatial-primary-v1/run-command.py').read_bytes())
print(json.dumps({'prepared': True, 'indexes': indexes}))
