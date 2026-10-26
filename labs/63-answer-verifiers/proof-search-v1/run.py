"""Generate original data, run the four proposers, preserve results/failures."""
from pathlib import Path
import argparse
import datetime
import platform
import sys
import time
from budget import DEFAULT_LIMITS, Ledger, check_ledger
from contracts import canonical_bytes, keys, require, sha, verify
from dataset import make_dataset, tasks, validate_dataset
from oracle import truth_reference
from search import STRATEGIES, run_search
from storage import (atomic_progress, check_sources, read_events, read_json,
                     snapshot, sources, write_new)

def prepare(seed, worlds):
    dataset = make_dataset(seed, worlds)
    validate_dataset(dataset)
    reference = {task['id']: truth_reference(task['world'], task['target']) for task in tasks(dataset)}
    for row in dataset['worlds']:
        labels = [reference[row['world_id'] + ':' + t]['entailed'] for t in row['targets']]
        require(sorted(labels) == [False, True], 'dataset_target_balance')
    return dataset, reference

def work_items(dataset, split):
    return [(task, strategy) for task in tasks(dataset, split) for strategy in STRATEGIES]

def assess(result, task, reference):
    require(result['task_id'] == task['id'] and result['task_sha256'] == sha(task), 'result_task')
    check_ledger(result['ledger'])
    status = result['status']
    require(status in ('proof', 'countermodel', 'unknown'), 'result_status')
    if status in ('proof', 'countermodel'):
        verdict = verify(task, result['evidence'], result['cache'], result['plan'])
        require(verdict['accepted'] and verdict['status'] == status, 'final_evidence')
        require((status == 'proof') == reference['entailed'], 'independent_truth_disagreement')
    else:
        require(result['evidence'] is None, 'unknown_with_final_evidence')

def summarize(dataset, split, results):
    stats = {s: {'proof': 0, 'countermodel': 0, 'unknown': 0, 'tasks': 0,
                 'costs_all': dict.fromkeys(DEFAULT_LIMITS, 0),
                 'costs_solved': dict.fromkeys(DEFAULT_LIMITS, 0),
                 'max_solved_candidates': 0, 'max_all_candidates': 0} for s in STRATEGIES}
    for row in results:
        entry = stats[row['strategy']]
        entry[row['status']] += 1
        entry['tasks'] += 1
        for key, value in row['ledger']['spent'].items():
            entry['costs_all'][key] += value
            if row['status'] != 'unknown':
                entry['costs_solved'][key] += value
        candidates = row['ledger']['spent']['candidates']
        entry['max_all_candidates'] = max(entry['max_all_candidates'], candidates)
        if row['status'] != 'unknown':
            entry['max_solved_candidates'] = max(entry['max_solved_candidates'], candidates)
    groups = {name: sum(row['split'] == name for row in dataset['worlds']) for name in ('train', 'validation', 'test')}
    return {'schema': 'horn-report-v1', 'dataset_sha256': sha(dataset), 'split': split,
            'world_counts': groups, 'task_counts': {k: v * 2 for k, v in groups.items()},
            'result_count': len(results), 'strategies': stats,
            'results_sha256': sha(results), 'model_calls': 0, 'training_runs': 0,
            'Lean_compilations': 0, 'scope': 'original finite positive-Horn worlds; deterministic hand-written proposers'}

def load_and_check(folder):
    context = read_json(folder / 'context.json')
    keys(context, ['schema', 'seed', 'worlds', 'split', 'limits', 'sources', 'dataset_sha256', 'reference_sha256'])
    require(context['schema'] == 'horn-run-v1' and context['split'] in ('train', 'validation', 'test'), 'context')
    Ledger(context['limits'])
    check_sources(folder, context)
    dataset, reference = prepare(context['seed'], context['worlds'])
    require(read_json(folder / 'inputs.json') == dataset and sha(dataset) == context['dataset_sha256'], 'dataset_replay')
    require(read_json(folder / 'reference.json') == reference and sha(reference) == context['reference_sha256'], 'reference_replay')
    saved = read_events(folder)
    items = work_items(dataset, context['split'])
    require(len(saved) <= len(items), 'extra_result')
    for row, (task, strategy) in zip(saved, items):
        expected = run_search(task, strategy, context['limits'])
        require(canonical_bytes(row) == canonical_bytes(expected), 'result_replay')
        assess(row, task, reference[task['id']])
    return context, dataset, reference, items, saved

def execute(folder, seed=17, worlds=1024, split='test', limits=None, resume=False, stop_after=None):
    folder = Path(folder).resolve()
    if resume:
        require(folder.is_dir() and not (folder / 'report.json').exists(), 'resume_requires_incomplete_run')
        context, dataset, reference, items, results = load_and_check(folder)
    else:
        folder.mkdir(parents=True, exist_ok=False)
        # Any failure from here leaves this run directory for inspection.
        context = {'schema': 'horn-run-v1', 'seed': seed, 'worlds': worlds, 'split': split,
                   'limits': dict(DEFAULT_LIMITS if limits is None else limits), 'sources': sources()}
        Ledger(context['limits'])
        dataset, reference = prepare(seed, worlds)
        context.update(dataset_sha256=sha(dataset), reference_sha256=sha(reference))
        write_new(folder / 'context.json', context)
        write_new(folder / 'inputs.json', dataset)
        write_new(folder / 'reference.json', reference)
        snapshot(folder)
        (folder / 'events.jsonl').open('xb').close()
        items, results = work_items(dataset, split), []
    number = len(list(folder.glob('execution-*.json'))) + 1
    started = time.monotonic()
    execution = {'python': sys.version, 'platform': platform.platform(),
                 'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 'resume': resume, 'prefix_results_replayed': len(results), 'new_results': 0,
                 'status': 'running', 'model_calls': 0}
    try:
        with (folder / 'events.jsonl').open('ab') as f:
            for task, strategy in items[len(results):]:
                row = run_search(task, strategy, context['limits'])
                assess(row, task, reference[task['id']])
                f.write(canonical_bytes(row))
                f.flush()
                results.append(row)
                execution['new_results'] += 1
                if len(results) % 32 == 0:
                    atomic_progress(folder, {'status': 'running', 'completed': len(results), 'total': len(items)})
                if stop_after is not None and execution['new_results'] >= stop_after:
                    raise RuntimeError('intentional_stop_after_results')
        report = summarize(dataset, context['split'], results)
        write_new(folder / 'report.json', report)
        execution['status'] = 'complete'
        atomic_progress(folder, {'status': 'complete', 'completed': len(results), 'total': len(items)})
        return report
    except Exception as exc:
        execution['status'] = 'failed'
        write_new(folder / f'failure-{number:04d}.json', {'error_type': type(exc).__name__, 'error': str(exc),
                  'completed': len(results), 'total': len(items), 'execution': number})
        atomic_progress(folder, {'status': 'failed', 'completed': len(results), 'total': len(items)})
        raise
    finally:
        execution['wall_seconds_after_preparation'] = time.monotonic() - started
        write_new(folder / f'execution-{number:04d}.json', execution)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=17)
    parser.add_argument('--worlds', type=int, default=1024)
    parser.add_argument('--split', choices=['train', 'validation', 'test'], default='test')
    parser.add_argument('--limits', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--stop-after', type=int)
    args = parser.parse_args()
    if args.resume and any(x in sys.argv for x in ['--seed', '--worlds', '--split', '--limits']):
        parser.error('resume uses the saved configuration; omit seed/worlds/split/limits')
    if args.stop_after is not None and args.stop_after < 1:
        parser.error('stop-after must be positive')
    report = execute(args.out, args.seed, args.worlds, args.split,
                     read_json(args.limits) if args.limits else None, args.resume, args.stop_after)
    print(canonical_bytes(report).decode('utf-8'), end='')

if __name__ == '__main__':
    main()
