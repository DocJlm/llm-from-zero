"""Freeze completed DARE primary research; source acquisition is not full reading."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FREEZE=ROOT/'research/reading/dare-primary-freeze.json'


def record(p):
    raw=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--verify',action='store_true');args=ap.parse_args()
    if args.verify:
        obj=json.loads(FREEZE.read_text(encoding='utf8'))
        for rec in obj['products']+obj['acquired_sources_not_all_read']:
            assert record(ROOT/rec['path'])==rec,rec['path']
        print(json.dumps({'passed':True,'products':len(obj['products']),'sources':len(obj['acquired_sources_not_all_read']),
                          'freeze_sha256':record(FREEZE)['sha256']}))
        return
    products=[]
    for directory in ['research','research/manifests','research/reading']:
        products.extend(p for p in (ROOT/directory).glob('dare-primary-*') if p.is_file() and p!=FREEZE)
    manifest=json.loads((ROOT/'research/manifests/dare-primary-code.json').read_text(encoding='utf8'))
    sources=[ROOT/r['path'] for r in manifest['sources']]
    sources+=list((ROOT/'.references/dare-primary/paper').glob('*'))
    sources=[p for p in sources if p.is_file()]
    checks=json.loads((ROOT/'research/reading/dare-primary-mechanism-check.json').read_text(encoding='utf8'))
    assert checks['passed'] and checks['count']==19
    assert record(ROOT/'research/dare-primary-mechanism-check.py')['sha256']==checks['script_sha256']
    out={'schema':'dare-primary-freeze-v1','date':'2026-09-20','status':'primary_reading_and_original_mechanism_checks_complete',
         'actual_reading':{'paper_full_text_pages':21,'visually_viewed_physical_pages':[1,3,4,5,6,7,8,9,14,15,16,17,18,19,20,21],
                          'numbered_figures':21,'numbered_tables':6,'code':manifest['summary'],
                          'details':['research/reading/dare-primary-paper-root.md','research/reading/dare-primary-code-root.md']},
         'original_checks':19,'scope':'No training, models, datasets, external API, upstream execution, GPU or paper-performance reproduction',
         'products':[record(p) for p in sorted(set(products))],
         'acquired_sources_not_all_read':[record(p) for p in sorted(set(sources))]}
    with FREEZE.open('x',encoding='utf8',newline='\n') as f:
        json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'products':len(products),'sources':len(sources),'freeze_sha256':record(FREEZE)['sha256']}))


if __name__=='__main__':
    main()
