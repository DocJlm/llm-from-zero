"""Verify frozen research identities; checksums make no claim about reading scope."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]

def collect(value, found):
    if isinstance(value, dict):
        if isinstance(value.get('path'), str) and isinstance(value.get('sha256'), str):
            path = ROOT / value['path']
            if not path.is_file():
                raise FileNotFoundError(path)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert digest == value['sha256'], value['path']
            found[value['path']] = digest
        for item in value.values():
            collect(item, found)
    elif isinstance(value, list):
        for item in value:
            collect(item, found)

results = []
groups = {
    'instruction-tuning': ['research/reading/instruction-tuning-primary-freeze.json',
        'research/manifests/instruction-tuning-primary-acquisition.json',
        'research/manifests/instruction-tuning-primary-projects.json'],
    'adaptation-design': ['research/reading/adaptation-design-freeze.json'],
}
for group, names in groups.items():
    found = {}
    for name in names:
        collect(json.loads((ROOT / name).read_text(encoding='utf-8')), found)
    results.append({'group': group, 'manifests': names, 'verified_count': len(found),
                    'reference_count': sum(x.startswith('.references/') for x in found),
                    'verified': found})
out = ROOT / 'research/reading/sft-adaptation-root-intake.json'
out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps([{k: v for k, v in row.items() if k != 'verified'} for row in results], indent=2))
