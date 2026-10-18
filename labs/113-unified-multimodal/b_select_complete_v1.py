"""Validation selector with full reconstruction coverage eligibility."""
from pathlib import Path
import argparse
import json
import traceback
import b_unified_experiment_v1 as b
import data_eval_v1 as material


def eligible_key(metrics, step):
    r = metrics['tasks']['R']
    if (r['requests'], r['format_valid'], r['mse_count']) != (96, 96, 96):
        raise ValueError('R must have 96 format-valid, scored outputs; missing failures are not low MSE')
    return b.selection_key(metrics, step)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); args.output.mkdir(parents=True, exist_ok=False)
    try:
        cfg, _, _ = b.setup(); candidates = []; profile = None
        for directory in args.runs:
            meta, metrics = b.load_candidate(directory, cfg)
            current = (meta['profile'], meta['inference_device'])
            if profile is not None and current != profile:
                raise ValueError('cannot mix training profiles or inference devices')
            profile = current
            candidates.append({'run': str(Path(directory).resolve()), 'checkpoint': meta['checkpoint'],
                               'checkpoint_sha256': meta['checkpoint_sha256'], 'step': meta['next_step'],
                               'key': eligible_key(metrics, meta['next_step']), 'tasks': metrics['tasks']})
        material.dump(args.output/'selection.json',
                      {'eligibility': 'R full 96 format-valid scored outputs', 'rule': cfg['selection'],
                       'chosen': max(candidates, key=lambda c: c['key']), 'all_candidates': candidates,
                       'profile': profile[0], 'protocol': b.protocol(cfg),
                       'selection_code_sha256': b.sha(__file__),
                       'selection_addendum_sha256': b.sha(b.HERE/'B_SELECTION_ADDENDUM_V1.md')})
    except Exception:
        material.dump(args.output/'failure.json', {'error': traceback.format_exc()})
        raise
    print(json.dumps({'status': 'selected_from_complete_validation', 'output': str(args.output)}))


if __name__ == '__main__':
    main()
