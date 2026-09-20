"""Read-only identity intake for four completed research/design packages."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
packages = [
    ('research/reading/distillation-primary-freeze.json', '7a9518c501dbe05386157da43a2f5dc6a7424673402a23e41ada87993c8e02e5', ('products', 'sources_acquired_not_all_fully_read')),
    ('research/reading/task-arithmetic-primary-freeze.json', 'c4dab6e7da65f4c23866ce5a05352a7500e379b29c22c8b127aba07565d6d6b2', ('artifacts', 'sources')),
    ('research/reading/merging-primary-freeze.json', '19a9881250217b0a5c80c6e8fd5385146a176820874eedf3ffb9a5a970d320f5', ('products', 'sources')),
    ('research/reading/distillation-lab-design-freeze.json', 'd3ebe47528b8ec148647194e7928d3ecf486a121c2df5da501aa6af6bdc0a4ba', ('products', 'dependencies')),
]
report = []
for path, expected, groups in packages:
    raw = (ROOT / path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == expected, path
    m = json.loads(raw)
    counts = {}
    for group in groups:
        for row in m[group]:
            content = (ROOT / row['path']).read_bytes()
            assert hashlib.sha256(content).hexdigest() == row['sha256'], row['path']
            if 'bytes' in row:
                assert len(content) == row['bytes'], row['path']
        counts[group] = len(m[group])
    report.append({'path': path, 'sha256': expected, 'verified_counts': counts})
result = {'all_exact': True, 'packages': report,
          'initial_failure': 'First call assumed the distillation source key was sources. KeyError occurred before any output write; corrected to the existing explicit acquired-not-all-read key. Frozen packages unchanged.',
          'scope': 'Identity intake only. Actual reading and code checks are separately documented; no training rerun.'}
with (ROOT / 'research/reading/primary-research-root-intake.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print(json.dumps(result, ensure_ascii=False))
