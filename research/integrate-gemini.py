"""Freeze and integrate six reviewed Gemini pages, without publication."""
from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[1]
static=json.loads((ROOT/'research/gemini-drafts-static.json').read_text(encoding='utf-8'))
sources=[json.loads(line) for line in (ROOT/'research/reading/gemini-source-records.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(sources)==20 and len({r['id'] for r in sources})==20
for row in static['rows']:
    assert sha256((ROOT/row['file']).read_bytes()).hexdigest()==row['sha256']
    assert not (ROOT/'docs/zh-cn'/row['target']).exists()
for row in sources:
    assert sha256((ROOT/row['cache']).read_bytes()).hexdigest()==row['sha256'],row['id']
files=[ROOT/row['file'] for row in static['rows']]
files += sorted(p for p in (ROOT/'labs/42-gemini-evaluation').rglob('*')
                if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.md','.json'))
files += [ROOT/'research/check-gemini-drafts.mjs',ROOT/'research/gemini-drafts-static.json',
          ROOT/'research/plot-gemini-evaluation.py',ROOT/'research/gemini-evaluation-plot-provenance-v2.json']
files += list((ROOT/'docs/public/images/gemini').glob('*-v2.*'))
freeze=dict(status='reviewed_locally_not_published',date='2026-09-20',
            scope='Six root-written chapters; 36 answers, 101 parsed formulas; Lab42 standard-library checks and independent review. Source/media scope remains per reading ledger. Browser pending.',
            files=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha256(p.read_bytes()).hexdigest()) for p in files],
            sources=[dict(id=r['id'],path=r['cache'],sha256=r['sha256'],scope=r['scope']) for r in sources])
with (ROOT/'research/reading/gemini-topic-freeze.json').open('x',encoding='utf-8') as f:
    json.dump(freeze,f,ensure_ascii=False,indent=2);f.write('\n')
for row in static['rows']:
    dest=ROOT/'docs/zh-cn'/row['target']
    with dest.open('x',encoding='utf-8',newline='\n') as f:f.write((ROOT/row['file']).read_text(encoding='utf-8'))
print(f'Integrated {len(static["rows"])} reviewed pages; froze {len(files)} artifacts and {len(sources)} primary sources.')
