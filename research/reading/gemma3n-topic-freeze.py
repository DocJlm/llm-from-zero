"""Create the author bundle freeze once, after all content/validation is final."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
READING=ROOT/'research/reading'

def row(p):
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,
            'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

out=READING/'gemma3n-topic-freeze.json'
if out.exists():raise FileExistsError('Already frozen')
paths=set()
for p in READING.glob('gemma3n-topic-*'):
    if p.is_file():paths.add(p)
    elif p.is_dir():paths.update(q for q in p.rglob('*') if q.is_file() and '__pycache__' not in q.parts)
paths.update(p for p in (ROOT/'labs/38-gemma3n').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
pages=json.loads((READING/'gemma3n-topic-static-check.json').read_text(encoding='utf-8'))['pages']
for page,target in zip(pages,['models','papers','labs']):page['intendedPath']=f'docs/zh-cn/{target}/gemma-3n.md'
manifest={'date':'2026-09-20','state':'frozen_ready_for_root_review',
          'scope':'Gemma3n three drafts / original CPU Lab38 / three original mechanism papers. No docs/shared build or publishing.',
          'pages':pages,'files':[row(p) for p in sorted(paths)],
          'reference_cache':[row(p) for p in sorted((ROOT/'.references/google-primary/gemma3n-topic').rglob('*')) if p.is_file()],
          'read_scope_record':'research/reading/gemma3n-topic-source-records.jsonl',
          'old_freezes':[row(READING/n) for n in ['gemma3n-delivery-sha256.json','gemma-history-topic-freeze.json','kimi-k3-topic-freeze.json']]}
with out.open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'freeze':row(out),'files':len(manifest['files']),'private_cache':len(manifest['reference_cache'])},ensure_ascii=False,indent=2))
