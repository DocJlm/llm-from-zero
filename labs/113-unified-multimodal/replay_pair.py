"""Repeat the two brightness questions and three image samples for two original CPU checkpoints."""
from hashlib import sha256
from pathlib import Path
from struct import pack

import b_unified_experiment_v1 as b
import check_outputs as c
import data_eval_v1 as d


def main():
    root = c.DEFAULT
    b.configure('cpu')
    cfg, scenes, req = b.setup()
    lock = c.read(root/'selection.json')
    c.require(lock['protocol'] == b.protocol(cfg), 'run with the exact recorded versions')
    ids = ['f10-red-'+tone+'-top_left-solid/q-brightness' for tone in ['dim','bright']]
    ids += ['f10-red-dim-top_left-solid/'+k for k in ('r','e')] + ['test/g/red/top_left/solid/11']
    rows = {r['request_id']:r for r in req if r['split'] == 'test'}
    for rep in ('full','brightness_blind'):
        name = 'shared-'+rep+'-seed11'
        chosen = lock['jobs'][name]['chosen']
        path = root/'training'/name/('step-%06d.pt' % chosen['step'])
        c.require(c.digest(path) == chosen['checkpoint_sha256'], 'checkpoint')
        model, state = b.inference_model(path, cfg, 'cpu')
        c.require(state['profile'] == lock['jobs'][name]['profile'] and state['next_step'] == chosen['step'], 'profile')
        for mode in c.MODES:
            folder = root/'test'/name/mode
            reference = {p['request_id']:p for p in d.read_lines(folder/'predictions.jsonl')}
            for rid in ids:
                value, raw = b.predict_one(model, cfg, scenes, rows[rid], rep, 32, mode)
                p = reference[rid]
                c.require(all(p[k] == v for k,v in value.items()), 'changed output '+rid)
                if raw is not None:
                    data = pack('<768f', *raw.flatten().tolist())
                    c.require(sha256(data).hexdigest() == p['raw_sha256'], 'changed raw '+rid)
            print(name, chosen['step'], mode, *(reference[r]['answer'] for r in ids[:2]), '3 RGB matches')


if __name__ == '__main__':
    main()
