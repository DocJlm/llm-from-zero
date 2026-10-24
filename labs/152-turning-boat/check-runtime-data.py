from pathlib import Path
import argparse
import torch
from protocol import write_json, ROOT, file_sha
from runtime_data import Data, Sampler

def run(root, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    checks = []
    def check(name, ok):
        assert bool(ok), name
        checks.append(name)
    datasets = {role: Data(root, role) for role in ['train', 'val', 'generate', 'score']}
    check('all_roles_bind_same_manifest', len({d.identity for d in datasets.values()}) == 1)
    for role, d in datasets.items():
        rows = d.public()
        check(role+'_public_count', len(rows) == (1536 if role == 'train' else 256))
        a = d.source(rows[0])
        check(role+'_RGB32_source', a.shape == (32, 32, 3) and not a.flags.writeable)
    for role in ['val', 'generate', 'score']:
        d = datasets[role]
        check(role+'_frozen_eight', len(d.selected('diagnostic')) == 8)
    check('generation_and_score_same_frozen_requests', datasets['generate'].selected('diagnostic') == datasets['score'].selected('diagnostic'))
    for role in ['train', 'val']:
        d = datasets[role]
        batch = d.batch(d.public()[:2])
        check(role+'_full_shape_and_mask', list(batch['target'].shape) == [2, 3, 13, 32, 32] and
              list(batch['source'].shape) == [2, 3, 32, 32] and bool((batch['mask'].sum((2, 3)) == 19).all()))
    generation = datasets['generate']
    for name, operation in [('truth_method', generation.truths),
                            ('private_path', lambda: generation.read_bytes('private/targets-test.jsonl')),
                            ('cross_split_public', lambda: generation.read_bytes('public/train.jsonl'))]:
        try:
            operation()
        except ValueError:
            check(name+'_rejected_before_open', True)
        else:
            raise AssertionError(name)
    for relative in ['private/targets-test.jsonl', 'public/train.jsonl', 'private/worlds.jsonl']:
        try:
            with generation.audit.scope('generate', [generation.root/generation.public()[0]['source']]):
                (generation.root/relative).read_bytes()
        except PermissionError:
            check('actual_open_denied_'+relative, True)
        else:
            raise AssertionError(relative)
    ids = [r['id'] for r in datasets['train'].public()]
    first = Sampler(ids, 163)
    first.next(1544)
    second = Sampler(ids, 163)
    second.restore(first.state(), 1544)
    check('sampler_cross_epoch_restore', first.next(17) == second.next(17) and first.state() == second.state())
    bad = first.state()
    bad['position'] += 1
    try:
        second.restore(bad, first.drawn)
    except ValueError:
        check('sampler_wrong_cursor_rejected', True)
    else:
        raise AssertionError('sampler cursor')
    report = {'passed': True, 'checks': len(checks), 'check_names': checks, 'neural_calls': 0,
              'actual_denied_opens': sum(not r['allowed'] for r in generation.audit.events),
              'scope': 'Adopted Python read paths and role methods, not an OS sandbox',
              'source_files': [{'path': n, 'sha256': file_sha(ROOT/n)} for n in ['runtime_data.py', 'read_audit.py', 'protocol.py']]}
    write_json(out/'report.json', report)
    write_json(out/'read-audit.json', {k: d.audit.events for k, d in datasets.items()})
    print({k: report[k] for k in ['passed', 'checks', 'actual_denied_opens', 'neural_calls']})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.out)
