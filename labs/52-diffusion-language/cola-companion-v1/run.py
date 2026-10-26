"""Run this independent standard-library companion from any working directory."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
from core import distribution, score, trajectory, visibility

D = Path(__file__).resolve().parent


def default_fixture():
    gold = [{'task': t, 'id': str(i), 'answer': a} for t, answers in
            [('alpha', 'ABCD'), ('beta', 'DABC')] for i, a in enumerate(answers)]
    predictions = [dict(x) for x in gold if (x['task'], x['id']) not in [('alpha', '3')]]
    predictions[1]['answer'] = 'not B'
    predictions[4]['answer'] = ''
    predictions[6]['answer'] = 'B'
    predictions += [dict(predictions[5]), {'task': 'extra', 'id': '0', 'answer': 'A'}]
    serialize = lambda rows: ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True)+'\n' for x in rows)
    return serialize(gold), serialize(predictions)+'{bad json\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    for name, default in [('prior-first', '1/2'), ('decoder-first', '3/4'),
                          ('decoder-second', '1/4'), ('q-first', '1/2')]:
        p.add_argument('--'+name, default=default)
    for name, default in [('prefix', 3), ('budget', 5), ('block', 4), ('patch', 1), ('steps', 3), ('seed', 11)]:
        p.add_argument('--'+name, type=int, default=default)
    p.add_argument('--eos-index', type=int)
    p.add_argument('--sample-id', default='sample-0')
    p.add_argument('--truth', type=Path)
    p.add_argument('--predictions', type=Path)
    args = p.parse_args()
    if bool(args.truth) != bool(args.predictions):
        p.error('--truth and --predictions must be supplied together')
    if args.output.exists():
        p.error('refuse existing output directory')
    try:
        probability = distribution(args.prior_first, args.decoder_first, args.decoder_second, args.q_first)
        flow = trajectory(args.prefix, args.budget, args.block, args.patch, args.steps,
                          args.eos_index, args.seed, args.sample_id)
        truth, predictions = ((args.truth.read_bytes().decode('utf-8'), args.predictions.read_bytes().decode('utf-8'))
                              if args.truth else default_fixture())
        scored = score(truth, predictions)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    args.output.mkdir(parents=True, exist_ok=False)
    def write(name, data):
        text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)+'\n'
        with (args.output/name).open('x', encoding='utf-8', newline='\n') as f:
            f.write(text)
    write('truth.jsonl', truth)
    write('predictions.jsonl', predictions)
    report = {'schema': 'cola-companion-v1', 'scope': 'original exact/analytic and symbolic examples; zero neural calls',
              'probability': probability, 'trajectory': flow, 'visibility': visibility([3, 5], args.block),
              'scoring': scored}
    write('report.json', report)
    child = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(D/'analytic_checks.py'),
                            str((args.output/'analytic.json').resolve())], capture_output=True, text=True,
                           encoding='utf-8', check=False)
    write('analytic.log', child.stdout+child.stderr)
    if child.returncode:
        raise RuntimeError('analytic extension failed; preserve output and inspect analytic.log')
    record = lambda f: {'path': f.name, 'bytes': f.stat().st_size,
                       'sha256': hashlib.sha256(f.read_bytes()).hexdigest()}
    write('manifest.json', {'schema': 'cola-companion-manifest-v1',
                           'source': [record(f) for f in sorted(D.iterdir()) if f.is_file()],
                           'outputs': [record(f) for f in sorted(args.output.iterdir()) if f.is_file()]})
    print(json.dumps({'output': str(args.output), 'returned': len(flow['returned']),
                      'events': len(flow['events']), 'elbo': probability['elbo'],
                      'scoring_complete': scored['complete'], 'neural_calls': 0}))


if __name__ == '__main__':
    main()
