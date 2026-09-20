"""Read existing Lab62 JSON only; never import author code or evaluate a model."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'labs/62-group-relative-objectives/outputs/cpu-formal-v1'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

report = read(OUT / 'report.json')
storage = read(OUT / 'storage-checks.json')
results = report['results']
metadata = results['metadata']
summary = {
    'scope': 'Read saved JSON only. No Lab62 imports, grading, objective evaluations, derivatives or FD.',
    'report_keys': list(report),
    'execution': report['execution'],
    'verification': report['verification'],
    'generation_sources': report['generation_sources'],
    'provenance': report['provenance'],
    'result_structure': {k: {'type': type(v).__name__, 'length': len(v)} for k, v in results.items()},
    'first_ordered': results['ordered_groups'][0],
    'display_ABBC': next(g for g in results['ordered_groups'] if g['id'] == 'ABBC'),
    'counted_groups': results['counted_groups'],
    'evaluations': [{k: v for k, v in row.items() if k != 'groups'} for row in results['evaluations']],
    'exact_means': results['exact_means'],
    'finite_differences': results['finite_differences'],
    'metadata': {k: v for k, v in metadata.items() if k != 'acceptance'},
    'acceptance': [{k: v for k, v in row.items() if k != 'patterns'} for row in metadata['acceptance']],
    'storage': storage,
    'stages': [],
}
for path in sorted((OUT / 'stages').glob('*.json')):
    stage = read(path)
    state = stage['state']
    summary['stages'].append({
        'filename': path.name, 'schema': stage['schema'], 'stage': stage['stage'],
        'state_keys': list(state), 'result_keys': list(state['results']),
        'completed_stages': state['completed_stages'], 'current_stage': state['current_stage'],
        'current_unit': state['current_unit'], 'available_partial': state['available_partial'],
        'counters': state['counters'], 'storage_checks': state.get('storage_checks'),
    })
target = ROOT / 'research/reading/grpo-independent-numerical-inspection.json'
target.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
