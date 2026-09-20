"""Freeze/recheck exact research files; this performs no model/code execution."""
from pathlib import Path
import argparse, hashlib, json
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/process-verifier-primary-freeze.json'

def row(path):
    b = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(b),
            'sha256': hashlib.sha256(b).hexdigest()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        record = json.loads(OUT.read_text(encoding='utf-8'))
        for item in record['products'] + record['sources']:
            assert row(ROOT / item['path']) == item, item['path']
        assert len(record['products']) == 13
        assert len(record['sources']) == 74
        print(json.dumps({'verified_products': 13, 'verified_sources': 74,
                          'freeze_sha256': hashlib.sha256(OUT.read_bytes()).hexdigest(),
                          'scope': 'file identities only; 0 model/upstream execution'}, indent=2))
        return
    if OUT.exists():
        raise FileExistsError(OUT)
    manifest = ROOT / 'research/manifests/testtime-primary-acquisition.json'
    source_paths = [manifest]
    for record in json.loads(manifest.read_text(encoding='utf-8'))['records']:
        if record['id'] != 'verify-step-by-step-v1':
            continue
        source_paths.append(ROOT / record['path'])
        for page in record.get('pages', []):
            source_paths.extend(ROOT / page[key]['path'] for key in ('text', 'image'))
    source_paths.extend(sorted((ROOT / '.references/testtime-primary/verify-step-by-step-v1').glob('process-detail-*.png')))
    code_sources = json.loads((ROOT / 'research/reading/process-verifier-primary-code-sources.json').read_text(encoding='utf-8'))
    for entry in code_sources['sources']:
        p = ROOT / entry['path']
        actual = row(p)
        assert all(actual[k] == entry[k] for k in ('path', 'bytes', 'sha256'))
        source_paths.append(p)
    products = sorted(p for parent in (ROOT/'research', ROOT/'research/reading')
                      for p in parent.glob('process-verifier-primary-*') if p.is_file() and p != OUT)
    assert len(products) == 13, len(products)
    assert len(source_paths) == len(set(source_paths)) == 74, len(source_paths)
    record = {'schema': 'process-verifier-primary-freeze-v1', 'paper': '2305.20050v1',
              'scope': '29 pages full TXT/images, all figures/tables/appendices; 4 small code files full, one directory inventory partial; no model execution',
              'products': [row(p) for p in products], 'sources': [row(p) for p in sorted(source_paths)]}
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'products': len(products), 'sources': len(source_paths),
                      'freeze_sha256': hashlib.sha256(OUT.read_bytes()).hexdigest()}, indent=2))

if __name__ == '__main__':
    main()
