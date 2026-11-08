"""Export the fixed Lab64 choices and the runnable standard-library exercise."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/64-test-time-selection'
REFERENCE = LAB / 'outputs/formal-v1/report.json'
DATA = ROOT / 'docs/.vitepress/theme/data/lab64-choices.json'
PACKAGE = ROOT / 'docs/public/labs/candidate-selection/lab64-selection.zip'


def export():
    fixture = json.loads((LAB / 'fixture.json').read_bytes())
    report = json.loads(REFERENCE.read_bytes())
    pools = []
    for pool in fixture['pools']:
        candidates = [
            {key: candidate[key] for key in ('id', 'text', 'answer', 'outcome_score', 'step_scores')}
            for candidate in pool['candidates']
        ]
        rows = []
        for row in report['pools'][pool['id']]['rows']:
            rows.append({
                'ids': row['ids'],
                'coverage': bool(row['coverage']),
                'choices': {
                    method: {'id': choice['id'], 'scoringCalls': choice['cost']['verifier_calls']}
                    for method, choice in row['choices'].items()
                },
            })
        pools.append({'id': pool['id'], 'prompt': pool['prompt'], 'unit': pool['unit'],
                      'gold': fixture['evaluation_only']['gold_answers'][pool['id']]['value'],
                      'candidates': candidates, 'rows': rows})
    DATA.write_bytes((json.dumps(pools, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf8'))

    files = {name: (LAB / name).read_bytes() for name in (
        'run.py', 'mechanisms.py', 'checks.py', 'storage.py', 'oracle.py', 'verify_saved.py', 'fixture.json'
    )}
    files['README.md'] = Path(__file__).with_name('download-readme.md').read_bytes()
    files['LICENSE.md'] = (ROOT / 'LICENSE.md').read_bytes()
    files['THIRD_PARTY_NOTICES.md'] = (ROOT / 'THIRD_PARTY_NOTICES.md').read_bytes()
    reference_hash = sha256(REFERENCE.read_bytes()).hexdigest()
    manifest = {'reference_report_sha256': reference_hash,
                'files': {name: sha256(data).hexdigest() for name, data in files.items()}}
    files['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    PACKAGE.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PACKAGE, 'w') as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo('lab64-selection/' + name, (2026, 11, 8, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    print('Exported', sum(len(p['rows']) for p in pools), 'candidate subsets and', len(files), 'package members.')


if __name__ == '__main__':
    export()
