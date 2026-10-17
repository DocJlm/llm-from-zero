"""Export frozen Lab106 author inputs/results for browser teaching; no lab execution."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / 'labs/106-speech-generation'
OUT = ROOT / 'docs/.vitepress/theme/data/speech-generation-examples.json'
ACCEPTED = ROOT / 'research/speech-generation-exercises-acceptance-v1.json'


def identity(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def main():
    accepted = {item['path']: item for item in json.loads(ACCEPTED.read_bytes())['prior_lab_files_unchanged']}
    used = {}

    def read(path):
        info = identity(path)
        if info != accepted[info['path']]:
            raise ValueError('Frozen Lab106 source changed: ' + info['path'])
        used[info['path']] = info
        return json.loads(path.read_bytes())

    def observations(folder):
        data = read(LAB / 'results' / folder / 'report.json')
        return {item['id']: item['observed'] for item in data['checks']}

    a = read(LAB / 'authored-inputs-v1.json')
    schedule = read(LAB / 'codec-schedule-inputs-v1.json')
    b = read(LAB / 'playback-events-inputs-v1.json')
    c = read(LAB / 'quality-coverage-inputs-v1.json')['payload']
    a_results = observations('condition-duration-v1')
    schedule_results = observations('codec-schedule-v1')
    playback_results = observations('playback-events-v1')
    quality_results = observations('quality-coverage-v1')
    alignment = read(LAB / 'results/training-v1/alignment.json')
    scenarios = {item['id']: item for item in b['primary_scenarios']}
    actual = {item['id']: item for group in playback_results.values()
              for item in group.get('scenarios', [])}
    selected = ['P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P09', 'P11']
    playback = {key: {
        'config': scenarios[key]['config'], 'events': scenarios[key]['events'],
        'actual': actual[key]['actual'], 'coverage': actual[key]['coverage'],
    } for key in selected}
    output = {
        'scope': 'author_math_and_saved_Lab106_results_not_audio_model_measurements',
        'condition': a['condition_targets'],
        'duration': {k: a['duration'][k] for k in
                     ['labels', 'features', 'counts', 'alternative_same_length',
                      'second_features', 'second_counts', 'storage_frames']},
        'recurrence': {k: a['recurrence'][k] for k in ['initial', 'increment', 'target']},
        'stopping': {k: a['stopping'][k] for k in
                     ['probabilities', 'truncated_probabilities', 'threshold']},
        'codec': {'table': schedule['primary'], 'frame_ms': schedule['frame_ms'],
                  'patterns': [{k: p[k] for k in ['id', 'delays']} for p in schedule['patterns']]},
        'playback': playback,
        'production': playback_results['B01']['metrics'],
        'quality': {'rating_plan': c['rating_plan'], 'ratings': c['ratings'],
                    'materials': c['materials'], 'runs': c['runs'],
                    'results': {k: quality_results[k] for k in ['C01', 'C02', 'C03', 'C04', 'C05', 'C06', 'C09']}},
        'training': {k: alignment[k] for k in [
            'residual_targets', 'wrong_shifted_residual_targets', 'residual_count',
            'wrong_shifted_residual_count', 'direct_residual_ce', 'source_default_residual_ce']},
        'baseline_checks': {
            'A1': {k: a_results[k] for k in ['G01', 'G03', 'G05', 'G06', 'G10', 'G11']},
            'A2': {k: schedule_results[k] for k in ['H02', 'H03', 'H04', 'H05']},
        },
        'sources': list(used.values()),
    }
    OUT.write_bytes((json.dumps(output, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf8'))
    receipt = {'scope': 'Frozen Lab106 teaching export; no experiment rerun',
               'sources': list(used.values()), 'output': identity(OUT),
               'script': identity(Path(__file__)), 'experiment_rerun': False,
               'model_execution': False}
    (ROOT / 'research/speech-generation-interaction-source-v1.json').write_bytes(
        (json.dumps(receipt, ensure_ascii=False, indent=2) + '\n').encode('utf8'))
    print(json.dumps({'output': identity(OUT), 'sources': len(used)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
