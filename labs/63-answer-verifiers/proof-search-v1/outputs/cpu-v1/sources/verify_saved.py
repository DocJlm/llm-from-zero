"""Replay saved evidence using current trusted code, not archived Python."""
from pathlib import Path
import argparse
from contracts import canonical_bytes, require
from run import load_and_check, summarize
from storage import read_json, write_new

def verify_saved(folder):
    folder = Path(folder).resolve()
    require((folder / 'report.json').is_file(), 'incomplete_run')
    require(not list(folder.glob('*.tmp')), 'unfinished_output_transaction')
    context, dataset, reference, items, results = load_and_check(folder)
    require(len(results) == len(items), 'missing_result')
    report = summarize(dataset, context['split'], results)
    require(canonical_bytes(report) == canonical_bytes(read_json(folder / 'report.json')), 'report_replay')
    require(read_json(folder / 'progress.json') == {'status': 'complete', 'completed': len(items), 'total': len(items)}, 'progress_state')
    return {'status': 'passed', 'worlds': len(dataset['worlds']), 'independent_truth_tables': len(reference),
            'assignments_examined': len(reference) * 256, 'search_results_replayed': len(results),
            'sources_executed_from_saved_output': False, 'model_calls': 0, 'Lean_compilations': 0}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir', type=Path)
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    result = verify_saved(args.run_dir)
    if args.record:
        write_new(args.record, result)
    print(canonical_bytes(result).decode('utf-8'), end='')

if __name__ == '__main__':
    main()
