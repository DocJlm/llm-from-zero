from pathlib import Path
import hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
BASE = 'd77704aee1cb343b7e1c13f7dd9cfcbecf257298'

def git(*a):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *a], cwd=R)

assert git('rev-parse', 'HEAD').decode().strip() == BASE
assert not git('diff', 'HEAD', '--name-only').strip()
files = ['HANDOFF.md', 'research/first-edition-remaining-20261021.md',
         'research/implementation-log.md', 'research/model-source-inbox.json']
for rel in files:
    p = D/'before'/rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write((R/rel).read_bytes())
indexes = []
for label, path in [('docs', 'docs/zh-cn'), ('labs', 'labs')]:
    data = git('ls-files', '-s', '-z', '--', path)
    with (D/(label+'-index.bin')).open('xb') as f:
        f.write(data)
    indexes.append({'label': label, 'path': path, 'records': len(data.rstrip(b'\0').split(b'\0')),
                    'sha256': hashlib.sha256(data).hexdigest()})
start = {'date': '2026-10-27', 'parent_commit': BASE, 'previous_goal_turn': 'progress',
    'goal_status': 'active', 'before_files': files, 'indexes': indexes,
    'scope': 'Reconcile Seed systems adoption; map Mistral family primary sources; fully read historical Mistral7B and Mixtral reports with figures and finite arithmetic.',
    'formal_content_before': 409, 'navigation': 7, 'new_agents': 0, 'paid_cloud_usage': 0, 'public_release': False}
with (D/'start.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(start, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(start, ensure_ascii=False))
