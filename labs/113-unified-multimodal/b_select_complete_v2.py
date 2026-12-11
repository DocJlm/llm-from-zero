"""Select only after verifying every scheduled checkpoint and its reconstruction coverage."""
from collections import Counter
from pathlib import Path
import argparse
import json
import traceback
from b_job_plan_v1 import validation_checkpoints
import b_select_complete_v1 as eligibility
import b_unified_experiment_v1 as b
import data_eval_v1 as material


def verify_step_coverage(candidates, planned):
    counts = Counter(candidate['step'] for candidate in candidates)
    missing = sorted(set(planned).difference(counts))
    repeated = sorted(step for step, count in counts.items() if count > 1)
    unexpected = sorted(counts.keys() - set(planned))
    if missing or repeated or unexpected:
        raise ValueError(f'validation schedule mismatch: missing={missing}, repeated={repeated}, unexpected={unexpected}')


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
                               'key': eligibility.eligible_key(metrics, meta['next_step']), 'tasks': metrics['tasks']})
        planned = validation_checkpoints(cfg)
        verify_step_coverage(candidates, planned)
        pending = args.output/'selection.tmp'
        material.dump(pending,
                      {'eligibility': 'R full 96 format-valid scored outputs', 'rule': cfg['selection'],
                       'chosen': max(candidates, key=lambda c: c['key']), 'all_candidates': candidates,
                       'validation_checkpoints': planned, 'profile': profile[0],
                       'inference_device': profile[1], 'protocol': b.protocol(cfg),
                       'selection_code_sha256': b.sha(__file__),
                       'eligibility_code_sha256': b.sha(eligibility.__file__),
                       'selection_addendum_sha256': b.sha(b.HERE/'B_SELECTION_ADDENDUM_V1.md')})
        pending.replace(args.output/'selection.json')
    except Exception:
        material.dump(args.output/'failure.json', {'error': traceback.format_exc()})
        raise
    print(json.dumps({'status': 'selected_from_complete_validation', 'output': str(args.output)}))


if __name__ == '__main__':
    main()
