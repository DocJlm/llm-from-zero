"""Two spawned CPU workers exchange counts and gradients over a local pipe.

Run next to Lab106's training_probe.py and training-inputs-v1.json.
This does not initialize a process group or exercise PyTorch DDP.
"""
import argparse
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
import tempfile
import time

import torch
import training_probe as lab

HERE = Path(__file__).resolve().parent
INPUT = HERE / 'training-inputs-v1.json'
PROBE = HERE / 'training_probe.py'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def exchange(connection, rank, window, field, value):
    message = (window, field, value)
    if rank == 0:
        connection.send(message)
    require(connection.poll(120), 'peer did not supply ' + field)
    step, key, received = connection.recv()
    require((step, key) == (window, field), 'out of order exchange')
    if rank == 1:
        connection.send(message)
    return received


def step(model, opt, schedule, data, rank, connection, index):
    local = [pair[rank] for pair in data['windows'][index]]
    own = lab.counts(data['items'], local)
    other = exchange(connection, rank, index, 'counts', own.tolist())
    den = own + torch.tensor(other, dtype=torch.int64)
    require(den.tolist() == data['expected_global_counts'][index], 'wrong denominator')
    opt.zero_grad(set_to_none=True)
    row = dict(assigned=local, local_counts=own.tolist(), counts=den.tolist(),
               skipped_empty=not bool(den.any()))
    if not row['skipped_empty']:
        row['rng_draw'] = torch.rand(4).tolist()
        for name in local:
            sums = model(*lab.tensors(data['items'], [name]))
            loss = lab.objective(sums, den, data['residual_weight'], scale=2)
            loss.backward()
        # An empty rank still contributes a zero tensor in a nonempty window.
        grads = {name: p.grad for name, p in model.named_parameters()}
        require(all(g is not None and torch.isfinite(g).all() for g in grads.values()), 'invalid gradient')
        row['local_max'] = max(float(g.abs().max()) for g in grads.values())
        peer = exchange(connection, rank, index, 'gradients', lab.plain(grads))
        require(peer.keys() == grads.keys(), 'parameter mismatch')
        for name, grad in grads.items():
            remote = torch.tensor(peer[name], dtype=grad.dtype)
            require(remote.shape == grad.shape, 'shape mismatch')
            grad.add_(remote).mul_(0.5)
        row['gradient'] = lab.plain(grads)
        opt.step()
        schedule.step()
    row['state'] = lab.state(model, opt, schedule)
    return row


def worker(rank, connection, folder, resume, identity):
    try:
        require(digest(INPUT) == identity['inputs'] and digest(PROBE) == identity['probe'], 'source changed')
        data = json.loads(INPUT.read_bytes())['distributed']
        torch.set_num_threads(data['threads'])
        model, opt, schedule = lab.setup(data)
        torch.manual_seed(9300 + rank)
        checkpoint = folder / f'worker-{rank}.pt'
        start = 0
        if resume:
            state = torch.load(checkpoint, weights_only=True, map_location='cpu')
            require(state['identity'] == identity and state['rank'] == rank, 'wrong checkpoint')
            require(state['cursor'] == state['updates'] == 1, 'wrong cursor')
            model.load_state_dict(state['model'])
            opt.load_state_dict(state['opt'])
            schedule.load_state_dict(state['schedule'])
            torch.set_rng_state(state['rng'])
            start = state['cursor']
        results = []
        for index in range(start, len(data['windows'])):
            row = step(model, opt, schedule, data, rank, connection, index)
            results.append(row)
            if index == 0:
                torch.save(dict(model=model.state_dict(), opt=opt.state_dict(),
                                schedule=schedule.state_dict(), rng=torch.get_rng_state(),
                                cursor=1, updates=1, rank=rank, identity=identity), checkpoint)
        path = folder / f'{rank}-{int(resume)}.json'
        path.write_text(json.dumps(results, allow_nan=False), encoding='utf8')
    finally:
        connection.close()


def run_pair(folder, resume, identity):
    context = mp.get_context('spawn')
    ends = context.Pipe(duplex=True)
    children = []
    try:
        for rank in range(2):
            proc = context.Process(target=worker, args=(rank, ends[rank], folder, resume, identity))
            proc.start()
            children.append(proc)
        for end in ends:
            end.close()
        deadline = time.monotonic() + 240
        for proc in children:
            proc.join(max(0, deadline - time.monotonic()))
            require(proc.exitcode == 0, 'worker failed or timed out')
        return [json.loads((folder / f'{rank}-{int(resume)}.json').read_bytes()) for rank in range(2)]
    finally:
        for end in ends:
            end.close()
        for proc in children:
            if proc.is_alive():
                proc.terminate()
                proc.join()
            proc.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Optional new JSON output file')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('choose a new output file')
    data = json.loads(INPUT.read_bytes())['distributed']
    require(data['world_size'] == 2 and len(data['windows']) == 3, 'requires the Lab106 two-worker input')
    identity = dict(inputs=digest(INPUT), probe=digest(PROBE), driver=digest(Path(__file__)))
    torch.set_num_threads(data['threads'])
    model, opt, schedule = lab.setup(data)
    torch.manual_seed(9300)
    reference = [lab.one_window(model, opt, schedule, data, w) for w in data['windows']]
    with tempfile.TemporaryDirectory(prefix='lab106-pipe-') as name:
        folder = Path(name)
        fresh = run_pair(folder, False, identity)
        resumed = run_pair(folder, True, identity)
    require(not folder.exists(), 'temporary directory still exists')
    for rank in range(2):
        require(fresh[rank][1:] == resumed[rank], 'restart differs from continuous run')
        require(fresh[rank][-1]['state'] == fresh[rank][-2]['state'], 'empty window changed state')
        require(fresh[rank][1]['local_counts'] == [1-rank, 0], 'second window data')
    require(fresh[1][1]['local_max'] == 0 < fresh[0][1]['local_max'], 'empty worker control')
    checks = []
    for i, expected in enumerate(reference):
        rows = [w[i] for w in fresh]
        require(rows[0]['state'] == rows[1]['state'], 'workers diverged')
        require(rows[0].get('gradient') == rows[1].get('gradient'), 'gradients differ across workers')
        require(all(row['counts'] == expected['counts'] for row in rows), 'count mismatch')
        require(all(row['skipped_empty'] == expected['skipped_empty'] for row in rows), 'skip mismatch')
        grad_error = lab.tree_difference(rows[0].get('gradient'), expected.get('gradient'))
        state_error = lab.tree_difference(rows[0]['state'], expected['state'])
        require(all(math.isfinite(d) and d <= data['tolerance'] for d in (grad_error, state_error)), 'reference mismatch')
        checks.append(dict(window=i+1, local_counts=[r['local_counts'] for r in rows],
                           local_max=[r.get('local_max') for r in rows], global_counts=expected['counts'],
                           skipped=expected['skipped_empty'], gradient_max_abs=grad_error, state_max_abs=state_error))
    updates = sum(not c['skipped'] for c in checks)
    require(updates == data['expected_optimizer_updates'], 'wrong update count')
    summary = dict(backend='multiprocessing.Pipe', torch=str(torch.__version__), device='cpu',
                   ddp=False, ranks=2, identity=identity, tolerance=data['tolerance'], windows=checks,
                   updates=updates, resumed_from_window=2, exact_resume=True, temporary_data_released=True)
    text = json.dumps(summary, indent=2, allow_nan=False)
    if args.out:
        with args.out.open('x', encoding='utf8', newline='\n') as f:
            f.write(text+'\n')
    print(text)


if __name__ == '__main__':
    main()
