"""Recount four archived submissions using SWE-bench Verified issue IDs (no inference)."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / '.references/devstral-20261108'
MANIFEST = ROOT / 'research/manifests/devstral-20261108.json'
RUNS = (
    '20250520_openhands_devstral_small',
    '20250725_sweagent_devstral_small_2507',
    '20251209_mini-v1.17.2_devstral-2512',
    '20251209_mini-v1.17.2_devstral-small-2512',
)


def unique_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f'Duplicate key {key}')
        values[key] = value
    return values


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def main():
    manifest = read(MANIFEST)
    for entry in manifest['benchmark_sources']:
        raw = (DATA / entry['file']).read_bytes()
        assert len(raw) == entry['bytes'] and sha256(raw).hexdigest() == entry['sha256']
    rows = pq.read_table(DATA / 'verified-test.parquet', columns=['instance_id', 'repo']).to_pylist()
    by_id = {row['instance_id']: row['repo'] for row in rows}
    assert len(by_id) == len(rows) == 500
    totals = Counter(by_id.values())
    solved_sets, summaries = {}, {}
    for run in RUNS:
        folder = DATA / run
        granular = folder / 'per_instance_details.json'
        if granular.is_file():
            details = read(granular)
            assert details.keys() == by_id.keys()
            assert all(type(r['resolved']) is bool and type(r['api_calls']) is int for r in details.values())
            solved = {key for key, r in details.items() if r['resolved']}
            extra = {'recorded_api_calls': sum(r['api_calls'] for r in details.values())}
        else:
            outcome = read(folder / 'results.json')
            for values in outcome.values():
                assert len(set(values)) == len(values) and set(values) <= by_id.keys()
            solved = set(outcome['resolved'])
            extra = {k: len(outcome[k]) for k in ('no_generation', 'no_logs')}
            by_time = read(folder / 'resolved_by_time.json')
            assert sum(r['total'] for r in by_time.values()) == len(rows)
            assert sum(r['resolved'] for r in by_time.values()) == len(solved)
        solved_sets[run] = solved
        counts = Counter(by_id[key] for key in solved)
        by_repo = {repo: {'total': total, 'resolved': counts[repo]} for repo, total in sorted(totals.items())}
        if not granular.is_file():
            assert by_repo == read(folder / 'resolved_by_repo.json')
        summaries[run] = {'issues': len(rows), 'resolved': len(solved),
                          'issue_percent': 100 * len(solved) / len(rows),
                          'equal_repo_percent': round(100 * sum(counts[r]/n for r,n in totals.items()) / len(totals), 3),
                          **extra, 'by_repo': by_repo}
    large, small = (solved_sets[key] for key in RUNS[2:])
    paired = {'both': len(large & small), 'large_only': len(large-small),
              'small_only': len(small-large), 'neither': len(by_id.keys() - (large | small))}
    assert sum(paired.values()) == len(rows)
    out = {'benchmark_revision': manifest['benchmark_revision'], 'source_files_verified': len(manifest['benchmark_sources']),
           'population': 'Verified test / 500 unique instance_id / 12 repos', 'submissions': summaries,
           'december_mini_swe_agent_pair_by_issue': paired, 'upstream_tests_or_models_executed': False}
    (HERE/'devstral-verified-20261108.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print([(key, r['resolved'], r['equal_repo_percent']) for key, r in summaries.items()], paired)


if __name__ == '__main__':
    main()
