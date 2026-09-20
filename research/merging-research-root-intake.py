"""Verify the three fixed research/design packages; does not infer reading from hashes."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {
    'ties-primary': 'a4d16d4baa6e85dae9cb9c96e363dfb44d4c076ed63ac710817c44913d5ee8ca',
    'mergekit-engineering': 'a1eb581cf128ff43e124369cd79a8d341b00abb7d55ba2edeb199be9d3a14161',
    'merging-lab-design': '461b9741a758850ac77ca4f40e10162ac5aaff3092489aea8e6ea1da8dfdd731',
}


def main():
    records = []
    for name, expected in PACKAGES.items():
        path = ROOT / 'research/reading' / (name + '-freeze.json')
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected, path
        package = json.loads(raw)
        counts = {}
        for key in ('products', 'artifacts', 'sources'):
            if key not in package:
                continue
            for item in package[key]:
                data = (ROOT / item['path']).read_bytes()
                assert len(data) == item['bytes'], item['path']
                assert hashlib.sha256(data).hexdigest() == item['sha256'], item['path']
            counts[key] = len(package[key])
        records.append({'package': name, 'freeze_sha256': expected, 'verified': counts})
    result = {'status': 'all_frozen_identities_match', 'scope': 'Identity only; actual root reading is documented in merging-research-root-review.md', 'packages': records}
    out = ROOT / 'research/reading/merging-research-root-intake.json'
    with out.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
