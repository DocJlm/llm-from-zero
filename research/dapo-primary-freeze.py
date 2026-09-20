"""Freeze and read-only verify the bounded DAPO research bundle.
Upstream snapshots are hash references, not files to publish with the book.
"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import argparse, json

ROOT=Path(__file__).resolve().parents[1]
FREEZE=ROOT/'research/reading/dapo-primary-freeze.json'

def identity(p):
    raw=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def semantic_checks():
    ledger=json.loads((ROOT/'research/reading/dapo-primary-reading-ledger.json').read_text(encoding='utf-8'))
    assert [p['physical_page'] for p in ledger['paper_pages']]==list(range(1,24))
    for page in ledger['paper_pages']:
        assert page['observation'] and page['status']=='read_complete_text_and_full_page_png'
        for key in ['txt','png']:
            entry=page[key];assert identity(ROOT/entry['path'])==entry
    for entry in ledger['code_files']:
        p=ROOT/entry['path'];assert sha256(p.read_bytes()).hexdigest()==entry['sha256']
        count=len(p.read_text(encoding='utf-8').splitlines());assert count==entry['line_count']
        assert all(1<=a<=b<=count for a,b in entry['read_ranges'])
        if entry['status']=='full_file_read':assert entry['read_ranges']==[[1,count]]
    assert sum(e['status']=='full_file_read' for e in ledger['code_files'])==17
    assert sum(e['status']=='partial_file_read' for e in ledger['code_files'])==4
    for entry in ledger['identical_supplement_mappings']:
        assert (ROOT/entry['path']).read_bytes()==(ROOT/entry['same_bytes_as']).read_bytes()
    design=ROOT/'research/reading/dapo-primary-arithmetic-design.md'
    assert sha256(design.read_bytes()).hexdigest()=='87e35e9c791e6c571a160b7b3b584648d908b6140f5396cd5839482f6e6b39fc'
    prior=json.loads((ROOT/'research/reading/dapo-primary-arithmetic-design-freeze.json').read_text(encoding='utf-8'))
    assert prior['checker_exists'] is False and prior['sha256']==sha256(design.read_bytes()).hexdigest()
    results=json.loads((ROOT/'research/reading/dapo-primary-arithmetic-results.json').read_text(encoding='utf-8'))
    assert results['status']=='passed' and len(results['checks'])==11 and results['failure'] is None
    assert all(c['passed'] for c in results['checks'])
    for entry in results['sources']:
        assert sha256((ROOT/entry['path']).read_bytes()).hexdigest()==entry['sha256']
    return {'paper_pages':23,'full_source_text_files':17,'partial_code_files':4,'identical_supplement_read_mappings':len(ledger['identical_supplement_mappings']),'arithmetic_checks':11}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['create','verify']);args=parser.parse_args()
    summary=semantic_checks()
    if args.action=='create':
        if FREEZE.exists():raise FileExistsError(FREEZE)
        products=[]
        for directory in ['research','research/manifests','research/reading']:
            products.extend(p for p in (ROOT/directory).glob('dapo-primary-*') if p.is_file() and p!=FREEZE)
        source_files=sorted(p for p in (ROOT/'.references/dapo-primary').rglob('*') if p.is_file())
        data={'schema':'dapo-primary-research-freeze-v1','frozen_utc':datetime.now(timezone.utc).isoformat(),
              'scope':'Bounded primary research, not course/lab delivery or model training. Snapshots remain uncommitted.',
              'reading_and_check_summary':summary,'products':[identity(p) for p in sorted(set(products))],
              'upstream_and_derived_sources':[identity(p) for p in source_files]}
        with FREEZE.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
    data=json.loads(FREEZE.read_text(encoding='utf-8'))
    for row in data['products']+data['upstream_and_derived_sources']:
        p=(ROOT/row['path']).resolve()
        assert p.is_relative_to(ROOT.resolve())
        assert identity(p)==row,row['path']
    print(json.dumps({'status':'verified','freeze':FREEZE.relative_to(ROOT).as_posix(),'sha256':sha256(FREEZE.read_bytes()).hexdigest(),
                      'products':len(data['products']),'sources':len(data['upstream_and_derived_sources']),**summary},ensure_ascii=False))

if __name__=='__main__':main()
