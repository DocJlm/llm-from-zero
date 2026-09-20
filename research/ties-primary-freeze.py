"""Freeze this bounded research package; do not modify existing source snapshots."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/ties-primary-freeze.json'

def entry(path):
    body=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}

def main():
    if OUT.exists(): raise FileExistsError(OUT)
    products=[]
    for folder in [ROOT/'research',ROOT/'research/reading',ROOT/'research/manifests']:
        products.extend(p for p in folder.glob('ties-primary-*') if p.is_file() and p != OUT)
    base=ROOT/'.references/ties-primary'
    sources=[]
    for name in ['arxiv-v2','neurips-2023','supplement','fixed-code']:
        sources.extend(p for p in (base/name).rglob('*') if p.is_file())
    sources.append(base/'merge_utils.raw.py')
    ledger=[json.loads(x) for x in (ROOT/'research/reading/ties-primary-reading.jsonl').read_text(encoding='utf-8').splitlines()]
    for r in ledger:
        assert entry(ROOT/r['path'])['sha256']==r['sha256']
        if r.get('image_viewed'):
            p=ROOT/r['path']
            filename=p.name.replace('-plain.txt','.png').replace('.txt','.png')
            assert entry(p.with_name(filename))['sha256']==r['image_sha256']
    formal_manifest=json.loads((ROOT/'research/manifests/ties-primary-paper-acquisition.json').read_text(encoding='utf-8'))
    for e in formal_manifest['files']:
        assert entry(ROOT/e['path'])['sha256']==e['sha256']
    code_manifest=json.loads((ROOT/'research/manifests/ties-primary-code-acquisition.json').read_text(encoding='utf-8'))
    for e in code_manifest['files']:
        assert entry(ROOT/e['path'])['sha256']==e['sha256']
    report={'schema':'ties-primary-freeze-v1','date':'2026-09-20',
            'products':[entry(p) for p in sorted(set(products))],
            'sources':[entry(p) for p in sorted(set(sources))],
            'actual_reading':{'formal_text_pages':list(range(1,24)),
                             'formal_images_viewed':[2,4,6,7,8,9,10,17,18,19,20,21,22,23],
                             'historical_supplement_text_and_image_pages':list(range(1,7)),
                             'selected_repository_files':12,'ledger_records':len(ledger)},
            'source_identity_checks':True,
            'scope':'No model training, weights, public docs, or repository commit/push.'}
    with OUT.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'products':len(products),'sources':len(sources),'freeze_sha256':entry(OUT)['sha256']}))

if __name__=='__main__':main()
