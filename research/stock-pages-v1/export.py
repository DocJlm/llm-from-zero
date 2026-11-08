"""Export a reproducible reader bundle and the held-out stock_62 records used by the page."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/164-stock-infilling'
SITE = ROOT / 'docs'
sys.path.insert(0, str(LAB))
from experiment import Card, EVENTS, FORMATS, prompt


def export():
    ref = LAB / 'reference-run'
    parent = json.loads((ref / 'split.json').read_bytes())['test'][0]
    rows = [json.loads(line) for line in (ref / 'predictions.jsonl').read_bytes().splitlines()]
    sample = [r for r in rows if r['split'] == 'test' and r['parent'] == parent]
    summary = json.loads((ref / 'summary.json').read_bytes())
    cards = {}
    for event in EVENTS:
        card = Card(parent, event, parent % 9 + 1)
        cards[event] = {'prefix': ''.join(card.prefix), 'suffix': ''.join(card.suffix),
                        'histories': {mode: prompt(card, mode) for mode in FORMATS}}
    data = {'parent': parent, 'cards': cards, 'sample': sample, 'test': {
        name: [x for x in model['measurements'] if x['split'] == 'test']
        for name, model in summary['models'].items()}}
    dest = SITE / '.vitepress/theme/data/stock-infilling.json'
    dest.write_bytes((json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n').encode())

    files = {p.name: p.read_bytes() for p in LAB.iterdir() if p.is_file() and p.suffix in {'.py', '.md'}}
    files.update({'reference-run/' + p.name: p.read_bytes() for p in ref.iterdir() if p.is_file()})
    files.update({name: (ROOT/name).read_bytes() for name in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})
    files['PACKAGE.json'] = (json.dumps({k: sha256(v).hexdigest() for k,v in sorted(files.items())}, indent=2) + '\n').encode()
    zip_path = SITE / 'public/labs/stock-infilling/stock-infilling.zip'
    zip_path.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(zip_path, 'w') as archive:
        for name, content in sorted(files.items()):
            entry = ZipInfo('stock-infilling/' + name, (2026, 11, 8, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, content, compress_type=ZIP_DEFLATED)
    print(f'Exported {len(sample)} stock_{parent} decisions, {len(files)} package members.')


if __name__ == '__main__':
    export()
