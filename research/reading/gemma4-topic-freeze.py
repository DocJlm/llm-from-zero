"""Create an immutable manifest of the explicitly assigned Gemma 4 package."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
READING=ROOT/'research/reading'
DEST=READING/'gemma4-topic-freeze.json'


def row(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    if DEST.exists(): raise FileExistsError('Freeze exists; use gemma4-topic-verify.py, do not replace it.')
    files=[]
    for p in READING.glob('gemma4-topic-*'):
        if p.is_file(): files.append(p)
        elif p.is_dir(): files.extend(x for x in p.rglob('*') if x.is_file())
    files.extend(p for p in (ROOT/'labs/40-gemma4').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    sources=json.loads((ROOT/'labs/40-gemma4/sources.json').read_text(encoding='utf-8'))['sources']
    reference={r['path']:row(ROOT/r['path']) for r in sources}
    page_root=ROOT/'.references/google-primary/gemma-4/arxiv-2607.02770v2/report-pages'
    for p in [*sorted(page_root.glob('page-*.txt')),
              *(page_root/f'page-{n:03}.png' for n in [2,3,4,5,6,7,8,16,17])]:
        reference[p.relative_to(ROOT).as_posix()]=row(p)
    result=dict(status='author_frozen_for_root_review',date='2026-09-20',
                scope='Gemma4 three original drafts, Lab40, own source notes and validation; no shared website edits',
                files=[row(p) for p in sorted(set(files))],reference_cache=list(reference.values()))
    with DEST.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(files=len(result['files']),references=len(reference),manifest=row(DEST)),ensure_ascii=False,indent=2))
