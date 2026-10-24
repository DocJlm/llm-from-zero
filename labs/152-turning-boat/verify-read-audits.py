"""Post-run producer audit: only this audit may inspect all split inventories."""
from pathlib import Path
import argparse, json
from protocol import jsonl, write_json

def run(data_root, runs, out):
    data_root, runs, out = Path(data_root), Path(runs), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    allowed, public = {}, {}
    for split in ['train', 'val', 'test']:
        rows = jsonl(data_root/'public'/f'{split}.jsonl')
        public[split] = {r['id']: r for r in rows}
        source_paths = {r[k] for r in rows for k in ['source', 'mirror']}
        base = {'manifest.json', f'public/{split}.jsonl'}|source_paths
        target_paths = set()
        for row in jsonl(data_root/'private'/f'targets-{split}.jsonl'):
            target_paths.update(row['target_frames'])
            target_paths.add(row['background_frame'])
        if split == 'test':
            allowed['generate'] = base
            allowed['score'] = base|target_paths|{'private/targets-test.jsonl'}
        else:
            allowed[split] = base|target_paths|{f'private/targets-{split}.jsonl'}
    reports = []
    def verify_data(events, context):
        assert events
        for event in events:
            role = event['role']
            assert role in allowed and event['allowed'] and not event['write'] and event['path'] in allowed[role], (context, event)
            split = role if role in ['train', 'val'] else 'test'
            assert set(event['request_ids']) <= set(public[split]), (context, event)
            if role == 'generate':
                assert not event['path'].startswith('private/')
                if event['path'].startswith('frames/'):
                    assert event['request_ids'] and all(event['path'] in [public['test'][i]['source'], public['test'][i]['mirror']] for i in event['request_ids'])
        reports.append({'context': context, 'events': len(events), 'passed': True})
    # Every completed actual training/generation CLI has a summary and read log,
    # including successful children retained from the initial checker failure.
    summary_count = 0
    for path in sorted(runs.rglob('summary.json')):
        summary = json.loads(path.read_bytes())
        if summary.get('kind') not in ['training152-v1', 'generation152-v1']:
            continue
        summary_count += 1
        audit = json.loads((path.parent/'read-audit.json').read_bytes())
        context = path.parent.relative_to(runs).as_posix()
        if summary['kind'] == 'training152-v1':
            assert set(audit) == {'train', 'val'}
            verify_data(audit['train'], context+'/train')
            verify_data(audit['val'], context+'/val')
        else:
            verify_data(audit, context)
    scores = []
    for arm in ['text', 'replace', 'concat']:
        for condition in ['correct', 'mirror']:
            directory = runs/f'evaluate-{arm}-{condition}-v1'
            result = json.loads((directory/'result.json').read_bytes())
            audit = json.loads((directory/'read-audit.json').read_bytes())
            assert not result['model_module_in_process'] and not result['renderer_module_in_process']
            verify_data(audit['data'], directory.name+'/data')
            expected_paths = {'predictions.jsonl', 'run-manifest.json'}
            for rid in result['expected_ids']:
                expected_paths.add('raw/'+rid+'.pt')
                expected_paths.update(f'clips/{rid}/frame-{f:03d}.png' for f in range(13))
            assert audit['outputs'] and all(e['role'] == 'score-output' and e['allowed'] and not e['write'] and e['path'] in expected_paths for e in audit['outputs'])
            assert set(e['path'] for e in audit['outputs']) == expected_paths
            scores.append({'arm': arm, 'condition': condition, 'actual_output_open_events': len(audit['outputs']),
                           'distinct_expected_files_read': len(expected_paths), 'passed': True})
    assert summary_count == 81 and len(scores) == 6
    report = {'passed': True, 'CLI_runs_audited': summary_count, 'data_streams': reports,
              'data_stream_count': len(reports), 'score_output_audits': scores,
              'generator_private_target_reads': 0, 'actual_input_and_output_reads_checked': True,
              'scope': 'Adopted Python open events checked against independently loaded split inventories; not an OS sandbox',
              'new_neural_forwards': 0}
    write_json(out/'report.json', report)
    print({k: report[k] for k in ['passed', 'CLI_runs_audited', 'data_stream_count', 'generator_private_target_reads']})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.runs, args.out)
