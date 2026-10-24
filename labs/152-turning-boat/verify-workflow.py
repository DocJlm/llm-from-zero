"""Recreate the bounded diagnostic workflow with fresh output directories."""
from pathlib import Path
import argparse, importlib, json, subprocess, sys, time
from protocol import ROOT, write_json, file_sha

def run(data, out):
    data, out = Path(data).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    provenance = []
    for name in ['protocol', 'runtime_data', 'read_audit', 'model', 'checkpoint', 'sampling', 'training', 'generation', 'scoring', 'evaluate']:
        module = importlib.import_module(name)
        path = Path(module.__file__).resolve()
        assert path.parent == ROOT.resolve(), (name, str(path))
        provenance.append({'module': name, 'path': path.name, 'sha256': file_sha(path)})
    write_json(out/'module-provenance.json', {'all_modules_from_current_extracted_root': True, 'modules': provenance})
    jobs = []
    def execute(label, script, args, expected_exit=0):
        command = [sys.executable, '-B', '-X', 'utf8', str(ROOT/script)]+[str(x) for x in args]
        started = time.perf_counter()
        with (out/(label+'.log')).open('xb') as stream:
            result = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        status = {'label': label, 'command': command, 'exit_code': result.returncode,
                  'expected_exit': expected_exit, 'seconds': time.perf_counter()-started}
        write_json(out/(label+'.status.json'), status)
        jobs.append(status)
        if result.returncode != expected_exit:
            raise RuntimeError('workflow job failed: '+label)
        print(label+' completed', flush=True)

    execute('data-roles-v1', 'check-runtime-data.py', ['--data', data, '--out', out/'data-roles-v1'])
    for arm in ['text', 'replace', 'concat']:
        common = ['--data', data, '--arm', arm, '--mode', 'diagnostic', '--seed', 152, '--threads', 2]
        execute(f'train-{arm}-continuous-v1', 'train.py', common+['--out', out/f'train-{arm}-continuous-v1'])
        execute(f'train-{arm}-first2-v1', 'train.py', common+['--stop-after', 2, '--out', out/f'train-{arm}-first2-v1'])
        execute(f'train-{arm}-resumed-v1', 'train.py', common+['--resume', out/f'train-{arm}-first2-v1/checkpoint.pt', '--out', out/f'train-{arm}-resumed-v1'])
    execute('training-check-v1', 'check-training.py', ['--data', data, '--runs', out, '--out', out/'training-check-v1'])
    for arm in ['text', 'replace', 'concat']:
        for condition in ['correct', 'mirror']:
            stem = arm+'-'+condition
            execute('generate-'+stem+'-v1', 'generate.py', ['--data', data, '--checkpoint', out/f'train-{arm}-continuous-v1/checkpoint.pt',
                    '--condition', condition, '--selection', 'diagnostic', '--seed', 152, '--threads', 2, '--out', out/f'generate-{stem}-v1'])
            execute('evaluate-'+stem+'-v1', 'evaluate.py', ['--data', data, '--predictions', out/f'generate-{stem}-v1',
                    '--arm', arm, '--condition', condition, '--selection', 'diagnostic', '--seed', 152, '--out', out/f'evaluate-{stem}-v1'])
    for arm in ['text', 'replace', 'concat']:
        for condition in ['correct', 'mirror']:
            label = f'generation-check-{arm}-{condition}-v2'
            execute(label, 'check-generation.py', ['--data', data, '--runs', out, '--arm', arm, '--condition', condition, '--out', out/label])
    execute('generation-state-check-v1', 'check-generation-state.py', ['--data', data, '--runs', out, '--out', out/'generation-state-check-v1'])
    execute('evaluation-check-v1', 'check-evaluation.py', ['--data', data, '--predictions', out/'generate-text-correct-v1', '--out', out/'evaluation-check-v1'])
    execute('paired-v1', 'compare-conditions.py', ['--runs', out, '--out', out/'paired-v1'])
    execute('gallery-v1', 'make-gallery.py', ['--data', data, '--runs', out, '--out', out/'gallery-v1'])
    execute('read-audit-v1', 'verify-read-audits.py', ['--data', data, '--runs', out, '--out', out/'read-audit-v1'])
    # Confirm the public CLI refuses to overwrite the completed directory before
    # initialization or any neural call. Keep the expected failed command log.
    existing = out/'generate-text-correct-v1'
    before = {p.relative_to(existing).as_posix(): file_sha(p) for p in existing.rglob('*') if p.is_file()}
    execute('existing-output-refusal', 'generate.py', ['--data', data, '--checkpoint', out/'train-text-continuous-v1/checkpoint.pt',
            '--selection', 'diagnostic', '--out', existing], expected_exit=1)
    assert before == {p.relative_to(existing).as_posix(): file_sha(p) for p in existing.rglob('*') if p.is_file()}
    counts = {'train_forwards': 0, 'validation_forwards': 0, 'backwards': 0, 'optimizer_updates': 0, 'generation_forwards': 0}
    summaries = 0
    for path in out.rglob('summary.json'):
        value = json.loads(path.read_bytes())
        if value.get('kind') == 'training152-v1':
            for key, n in value['physical_counters'].items():
                counts[key] += n
        elif value.get('kind') == 'generation152-v1':
            counts['generation_forwards'] += value['physical_counters']['model_forwards']
        else:
            continue
        summaries += 1
    assert counts == {'train_forwards': 144, 'validation_forwards': 768, 'backwards': 144, 'optimizer_updates': 36, 'generation_forwards': 1152}
    assert summaries == 81
    report = {'passed': True, 'jobs': jobs, 'job_count': len(jobs), 'physical_counters': counts,
              'completed_model_forwards': counts['train_forwards']+counts['validation_forwards']+counts['generation_forwards'],
              'CLI_summary_files': summaries, 'primary_quality_clips': 48, 'longest_training_updates': 6,
              'existing_output_refusal_preserved_all_files': True, 'full_learning_complete': False,
              'source_root': str(ROOT.resolve()), 'data_root': str(data), 'model_weights_downloaded': False,
              'module_provenance': 'module-provenance.json'}
    write_json(out/'workflow-report.json', report)
    print({k: report[k] for k in ['passed', 'job_count', 'physical_counters', 'completed_model_forwards']})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.out)
