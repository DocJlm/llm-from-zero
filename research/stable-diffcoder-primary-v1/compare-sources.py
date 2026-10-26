"""Identify byte duplicates and PDF text deltas; no reading credit."""
from pathlib import Path
import hashlib,json,difflib,re
ROOT=Path(__file__).resolve().parents[2]
STAGE=Path(__file__).resolve().parent
CACHE=ROOT/'.references/stable-diffcoder-primary-v1'
groups={}
for p in sorted((CACHE/'hf').rglob('*')):
    if p.is_file():
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        groups.setdefault(h,[]).append(p.relative_to(CACHE).as_posix())
(STAGE/'duplicate-map.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
diffs=[]
for n in range(1,23):
    a=(CACHE/f'extracted/stable-v2/page-{n:03}.txt').read_text(encoding='utf-8')
    b=(CACHE/f'extracted/stable-repo/page-{n:03}.txt').read_text(encoding='utf-8')
    if a!=b:
        diffs.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile=f'arxiv-p{n}',tofile=f'repo-p{n}'))
(CACHE/'extracted/paper-version-diff.txt').write_text(''.join(diffs),encoding='utf-8',newline='\n')
print(json.dumps({'groups':list(groups.values()),'diff_lines':len(diffs)},ensure_ascii=False,indent=2))
