"""CPU-only evaluation. Only open checkpoints from your own trusted training directory."""
import argparse
from pathlib import Path
import platform
import sys

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pairs import BASE, HERE, SEEDS, encode, groups, inventory, read, sha

sys.path.insert(0, str(BASE))
from fit import Predictor, weight_hash


@torch.inference_mode()
def measure(folder, own_training):
    assert encode(inventory()) == (HERE/'plan.json').read_bytes()
    plan = read(BASE/'frozen/plan.json')
    rows = list(groups(plan))
    ids = torch.tensor([seq for row in rows for seq in row['ids']], dtype=torch.long)
    assert tuple(ids.shape) == (180,5)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    results = []
    setup = read(folder/'setup.json')
    assert setup['seeds'] == list(SEEDS) == read(folder/'complete.json')
    assert setup['source'] == {n:sha(BASE/n) for n in ('fit.py','protocol.py')}
    assert setup['plan_sha256'] == sha(BASE/'frozen/plan.json')
    assert setup['order_sha256'] == plan['order_sha256']
    for seed in SEEDS:
        path = folder/str(seed)/'checkpoint.pt'
        receipt = read(path.with_name('receipt.json'))
        if not own_training:
            assert receipt == read(BASE/'reference'/str(seed)/'receipt.json')
        assert sha(path) == receipt['checkpoint_sha256']
        state = torch.load(path, map_location='cpu', weights_only=True)
        assert state['seed'] == seed == receipt['seed']
        assert state['step'] == receipt['steps'] == 2000
        assert state['plan_sha256'] == setup['plan_sha256']
        model = Predictor().float().eval()
        model.load_state_dict(state['model'], strict=True)
        before = weight_hash(model)
        assert before == receipt['before'] == receipt['after']
        assert sum(t.numel() for t in model.parameters()) == 109639
        logits = model(ids)[:, -1, :]
        assert tuple(logits.shape) == (180,7) and torch.isfinite(logits).all()
        assert torch.all(logits.topk(2).values.diff(dim=-1) < 0)
        after = weight_hash(model)
        assert before == after
        results.append(dict(seed=seed, before=before, after=after,
                            checkpoint=sha(path), logits=logits.tolist()))
    return dict(plan=sha(HERE/'plan.json'), protocol=sha(HERE/'pairs.py'), runner=sha(Path(__file__)),
                original_checkpoints=not own_training, torch=str(torch.__version__),
                python=platform.python_version(), threads=torch.get_num_threads(), device='cpu',
                model_sources=setup['source'], ids=ids.tolist(), results=results)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--own-training',action='store_true',help='Use your own completed five-seed rerun of the same plan')
    args=parser.parse_args()
    if args.out.exists():
        parser.error('Choose a new output file.')
    data=measure(args.folder,args.own_training)
    with args.out.open('xb') as handle:
        handle.write(encode(data))
    print(len(data['results'])*len(data['ids']), 'predictions', sha(args.out))
