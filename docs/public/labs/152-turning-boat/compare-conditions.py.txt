"""Paired correct/mirror comparisons; repeated recovery runs are not new samples."""
from pathlib import Path
import argparse, json
import numpy as np
import torch
from protocol import write_json
import checkpoint as ck

def run(runs, out):
    runs, out = Path(runs), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    results = []
    for arm in ['text', 'replace', 'concat']:
        scores = {c: json.loads((runs/f'evaluate-{arm}-{c}-v1/result.json').read_bytes()) for c in ['correct', 'mirror']}
        left, right = scores['correct'], scores['mirror']
        assert left['expected_ids'] == right['expected_ids'] and left['dataset_sha256'] == right['dataset_sha256']
        assert left['seed'] == right['seed'] == 152 and left['expected_requests'] == right['expected_requests'] == 8
        predictions = {c: {r['id']: r for r in [json.loads(s) for s in (runs/f'generate-{arm}-{c}-v1/predictions.jsonl').read_bytes().splitlines()]} for c in scores}
        pairs, by_world = [], {}
        for a, b in zip(left['rows'], right['rows']):
            rid = a['id']
            assert rid == b['id'] and a['world_id'] == b['world_id']
            pa, pb = predictions['correct'][rid], predictions['mirror'][rid]
            raw_a = torch.load(runs/f'generate-{arm}-correct-v1'/pa['raw_file'], map_location='cpu', weights_only=True)['pixels']
            raw_b = torch.load(runs/f'generate-{arm}-mirror-v1'/pb['raw_file'], map_location='cpu', weights_only=True)['pixels']
            assert pa['noise_seed'] == pb['noise_seed'] and torch.equal(raw_a[:, :, 0], raw_b[:, :, 0])
            maximum = float((raw_a[:, :, 1:]-raw_b[:, :, 1:]).abs().max())
            equal_pngs = pa['prediction']['frame_sha256'] == pb['prediction']['frame_sha256']
            if arm == 'text':
                assert torch.equal(raw_a, raw_b) and equal_pngs
            delta = int(a['metrics']['strict_success'])-int(b['metrics']['strict_success'])
            by_world.setdefault(a['world_id'], []).append(delta)
            pairs.append({'id': rid, 'world_id': a['world_id'], 'future_max_abs_difference': maximum,
                          'PNG_sequence_identical': equal_pngs, 'strict_correct_minus_mirror': delta,
                          'source_identity_same': pa['prediction']['source_sha256'] == pb['prediction']['source_sha256'],
                          'condition_identity_different': pa['prediction']['condition_sha256'] != pb['prediction']['condition_sha256']})
        assert all(p['source_identity_same'] and p['condition_identity_different'] for p in pairs)
        if arm != 'text':
            assert any(p['future_max_abs_difference'] > 0 for p in pairs)
        keys = list(by_world)
        rng = np.random.default_rng(15203)
        bootstrap = []
        for _ in range(1000):
            chosen = rng.integers(0, len(keys), size=len(keys))
            bootstrap.append(sum(sum(by_world[keys[i]]) for i in chosen)/sum(len(by_world[keys[i]]) for i in chosen))
        results.append({'arm': arm, 'paired_requests': 8, 'worlds': len(keys), 'pairs': pairs,
                        'correct_counts': left['counts'], 'mirror_counts': right['counts'],
                        'paired_world_bootstrap': {'replicates': 1000, 'seed': 15203, 'interval': np.quantile(bootstrap, [.025, .975]).tolist()},
                        'conditioning_sensitivity_is_not_task_success': True})
    report = {'passed': True, 'arms': results, 'primary_clips': 48, 'training_seeds_executed': [152],
              'longest_training_updates': 6, 'full_learning_or_population_quality_claim': False,
              'mirror_changes_multiple_visual_factors': True, 'new_neural_forwards': 0,
              'recovery_replays_excluded_from_quality_sample_count': True}
    write_json(out/'report.json', report)
    print({'passed': True, 'primary_clips': 48, 'max_differences': {r['arm']: max(p['future_max_abs_difference'] for p in r['pairs']) for r in results}})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.runs, args.out)
