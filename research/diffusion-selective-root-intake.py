"""Verify received frozen research identities; hashing is not a reading claim."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/diffusion-selective-root-intake.json'
assert not OUT.exists()
result = {'date': '2026-09-20', 'scope': 'Frozen author packages received before independent Lab51 checks and website integration.', 'packages': []}
for name in ('diffusion-language-dream-freeze.json', 'selective-state-drafts/lab51-freeze.json'):
    path = ROOT / 'research/reading' / name
    freeze = json.loads(path.read_text(encoding='utf-8'))
    entries = freeze.get('files', []) + freeze.get('sources', []) + freeze.get('artifacts', [])
    if 'inherited_acquisition_manifest' in freeze:
        entries.append(freeze['inherited_acquisition_manifest'])
    for row in entries:
        raw = (ROOT / row['path']).read_bytes()
        assert len(raw) == row['bytes'], row['path']
        assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
    result['packages'].append({'freeze': str(path.relative_to(ROOT)).replace('\\', '/'),
                               'freeze_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                               'verified_entries': len(entries)})
result['root_reading'] = {
    'dream': ['Entire primary notes, handoff, freeze, and original arithmetic-check script read. Original paper full reading belongs to author, not root.'],
    'lab51': ['Entire 910 draft, README, run record, mechanisms.py, state_io.py, oracle.py, verify_saved.py, run.py, check_examples.py read.',
              'Draft contains 11 missing backslashes before quad/qquad in math. KaTeX syntax success alone did not detect these literal letters; correct only the eventual formal copy.',
              'Independent verifier checks numerical prefix and identity digests but does not yet explicitly validate schema/core_version or exact identity source inventory; targeted independent probe pending.']}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
