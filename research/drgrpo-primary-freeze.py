"""Freeze this research packet; no numerical rerun or new reading declaration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/drgrpo-primary-freeze.json'
def identity(path):
    raw=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
p=argparse.ArgumentParser();p.add_argument('--verify',action='store_true');args=p.parse_args()
products=sorted(set(ROOT.glob('research/drgrpo-primary-*.py'))|set(ROOT.glob('research/manifests/drgrpo-primary-*.json'))|{x for x in ROOT.glob('research/reading/drgrpo-primary-*') if x.is_file() and x!=OUT})
sources=sorted(x for x in (ROOT/'.references/drgrpo-primary').rglob('*') if x.is_file())
ledger=json.loads((ROOT/'research/reading/drgrpo-primary-reading-ledger.json').read_text(encoding='utf-8'))
results=json.loads((ROOT/'research/reading/drgrpo-primary-check-results.json').read_text(encoding='utf-8'))
assert len(ledger['pages'])==20 and all(x['status']=='full_text_and_visual_read' for x in ledger['pages'])
assert results['count']==len(results['checks'])==17 and len(results['all_nine_ordered_pairs'])==9
assert identity(ROOT/'research/reading/drgrpo-primary-check-design.md')['sha256']==results['design_sha256']
assert identity(ROOT/'research/drgrpo-primary-check.py')['sha256']==results['script_sha256']
for obj in [ledger['pdf'],ledger['additional_visual'],*ledger['code'],*[v for page in ledger['pages'] for v in page['artifacts']]]:
    assert identity(ROOT/obj['path'])['sha256']==obj['sha256']
record={'schema':'drgrpo-primary-freeze-v1','products':list(map(identity,products)),'sources':list(map(identity,sources)),'scope':{'paper_pages_text_and_png_root':20,'additional_high_resolution_pages':1,'code_files_full':5,'code_files_partial':3,'checks_previously_run':17,'independent_second_reader':False,'upstream_execution':False,'training':False},'counts':{'products':len(products),'sources':len(sources)}}
if args.verify:
    assert json.loads(OUT.read_text(encoding='utf-8'))==record
else:
    with OUT.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
print(json.dumps({'status':'verified' if args.verify else 'frozen',**record['counts'],'freeze_sha256':sha256(OUT.read_bytes()).hexdigest()}))
