"""Actual weighted flow training and complete CPU optimizer/RNG recovery."""
import math
import torch
from model import BoatFlow, DEFAULT_CONFIG, flow_input, loss_parts
from protocol import ROOT, canonical, digest, read_json
from runtime_data import require, integer, Sampler
from scoring import score_clip
from sampling import batch_sample, quantize
import checkpoint as ck

def settings(arm, seed=152, mode='full', threads=2):
    require(arm in ['text', 'replace', 'concat'] and mode in ['full', 'diagnostic'], 'arm/mode')
    require(integer(seed, 0, 2**31-1) and integer(threads, 1, 32), 'seed/threads')
    return {'arm': arm, 'seed': seed, 'mode': mode, 'threads': threads,
            'updates': 6 if mode == 'diagnostic' else 2000, 'batch': 8, 'micro': 2,
            'lr': 3e-4, 'betas': (.9, .95), 'eps': 1e-8, 'weight_decay': .01,
            'grad_clip_norm': 1., 'val_every': 2 if mode == 'diagnostic' else 250,
            'val_selection': 'diagnostic' if mode == 'diagnostic' else 'full',
            'sampler_steps': 8 if mode == 'diagnostic' else 16, 'schedule': 'constant'}

def validate_settings(value):
    require(type(value) is dict and all(k in value for k in ['arm', 'seed', 'mode', 'threads']), 'settings fields')
    expected = settings(value['arm'], value['seed'], value['mode'], value['threads'])
    require(ck.identity(value) == ck.identity(expected), 'settings differ from frozen experiment')

def optimizer(model, s):
    return torch.optim.AdamW(model.parameters(), lr=s['lr'], betas=s['betas'], eps=s['eps'],
                            weight_decay=s['weight_decay'], foreach=False)

def generators(seed):
    return {name: torch.Generator().manual_seed(seed + offset) for name, offset in [('time', 21), ('noise', 31)]}

def counter():
    return {'train_forwards': 0, 'validation_forwards': 0, 'backwards': 0, 'optimizer_updates': 0}

def update(model, opt, data, rows, s, streams, counts):
    batch = data.batch(rows)
    epsilon = torch.randn(batch['target'].shape, generator=streams['noise'])
    times = torch.rand(len(rows), generator=streams['time'])
    noisy, velocity = flow_input(batch['target'], epsilon, times)
    denominator = float((1 + 31 * batch['mask'][:, None, 1:].float()).sum() * 3)
    require(denominator == 58068 * s['batch'], 'full-batch loss denominator')
    opt.zero_grad(set_to_none=True)
    total = 0.
    for start in range(0, len(rows), s['micro']):
        selection = slice(start, start + s['micro'])
        predicted = model(noisy[selection], batch['source'][selection], batch['tokens'][selection], times[selection], s['arm'])
        counts['train_forwards'] += 1
        numerator, local_denominator = loss_parts(predicted, velocity[selection], batch['mask'][selection])
        require(float(local_denominator) == 58068 * s['micro'], 'micro denominator')
        (numerator / denominator).backward()
        counts['backwards'] += 1
        total += float(numerator.detach()) / denominator
    require(all(p.grad is not None for p in model.parameters()), 'unexpected unused parameter tensor')
    norm = torch.nn.utils.clip_grad_norm_(model.parameters(), s['grad_clip_norm'], error_if_nonfinite=True)
    opt.step()
    opt.zero_grad(set_to_none=True)
    counts['optimizer_updates'] += 1
    return {'ids': batch['ids'], 'weighted_loss': total, 'denominator': denominator,
            'gradient_norm': float(norm), 'noise_sha256': ck.identity(epsilon),
            'time_sha256': ck.identity(times), 'model_sha256': ck.identity(model.state_dict())}

@torch.no_grad()
def validation(model, data, rows, s, counts, step):
    require(data.role == 'val', 'validation role')
    successes = 0
    errors = []
    model.eval()
    for start in range(0, len(rows), s['micro']):
        group = rows[start:start+s['micro']]
        source, tokens = data.inputs(group)
        raw = batch_sample(model, group, source, tokens, s['seed'], s['sampler_steps'], s['arm'], counts)
        for j, row in enumerate(group):
            original = data.source(row)
            frames, _ = quantize(raw[j:j+1], original)
            metric = score_clip(frames, data.truths()[row['id']], original, data.background(row), data.target(row))
            require(metric['protocol_valid'], 'validation image protocol')
            successes += int(metric['strict_success'])
            errors.append(metric['future_rgb_mae'])
    model.train()
    return {'step': step, 'ids': [r['id'] for r in rows], 'requests': len(rows),
            'strict_success': successes, 'valid_RGB_clips': len(errors),
            'future_rgb_mae': sum(errors)/len(errors) if errors else None,
            'model_sha256': ck.identity(model.state_dict())}

def best_key(metrics):
    return (-metrics['strict_success'], float('inf') if metrics['future_rgb_mae'] is None else metrics['future_rgb_mae'], metrics['step'])

def capture(model, opt, data, val_data, s, step, sampler, streams, history, logs, best, counts, train_ids, val_ids):
    require(all(p.grad is None for p in model.parameters()), 'only complete optimizer boundaries may be saved')
    return ck.clone({'kind': 'training152-v1', 'source_sha256': ck.source_identity('training152-v1'),
                     'plan_sha256': ck.plan_identity(), 'runtime': ck.runtime(), 'dataset_sha256': data.identity,
                     'config': model.config, 'settings': s, 'step': step, 'model': model.state_dict(),
                     'model_sha256': ck.identity(model.state_dict()), 'optimizer': opt.state_dict(),
                     'sampler': sampler.state(), 'generators': {k: g.get_state() for k, g in streams.items()},
                     'rng': ck.rng(), 'train_ids': train_ids, 'train_ids_sha256': digest(canonical(train_ids)),
                     'val_ids': val_ids, 'val_ids_sha256': digest(canonical(val_ids)),
                     'public_file_sha256': {split: data.index['public/'+split+'.jsonl']['sha256'] for split in ['train', 'val']},
                     'validation_history': history, 'training_log': logs, 'best': best,
                     'accumulation': {'pending_microbatches': 0, 'gradients_empty': True}, 'counters': counts})

def validate_optimizer(state, model, s, step):
    require(type(state) is dict and set(state) == {'state', 'param_groups'}, 'optimizer fields')
    fresh = optimizer(model, s).state_dict()
    require(state['param_groups'] == fresh['param_groups'], 'optimizer settings/parameter order')
    slots = state['state']
    expected_ids = fresh['param_groups'][0]['params']
    require(type(slots) is dict and set(slots) == (set(expected_ids) if step else set()), 'optimizer coverage')
    for pid, param in zip(expected_ids, model.parameters()):
        if step == 0:
            break
        slot = slots[pid]
        require(type(slot) is dict and set(slot) == {'step', 'exp_avg', 'exp_avg_sq'}, 'Adam moment fields')
        for name in ['exp_avg', 'exp_avg_sq']:
            value = slot[name]
            require(isinstance(value, torch.Tensor) and value.dtype == torch.float32 and value.shape == param.shape and bool(torch.isfinite(value).all()), 'Adam moment tensor')
        require(bool((slot['exp_avg_sq'] >= 0).all()), 'Adam second moment sign')
        value = slot['step']
        require(isinstance(value, torch.Tensor) and value.dtype == torch.float32 and value.shape == () and float(value) == step, 'Adam step')

def validate_state(state, dataset_id, expected_settings=None, train_ids=None, val_ids=None, public_digests=None):
    keys = {'kind', 'source_sha256', 'plan_sha256', 'runtime', 'dataset_sha256', 'config', 'settings', 'step',
            'model', 'model_sha256', 'optimizer', 'sampler', 'generators', 'rng', 'train_ids', 'train_ids_sha256',
            'val_ids', 'val_ids_sha256', 'public_file_sha256', 'validation_history', 'training_log', 'best', 'accumulation', 'counters'}
    require(type(state) is dict and set(state)-{'payload_sha256'} == keys, 'training state fields')
    require(state['kind'] == 'training152-v1' and state['source_sha256'] == ck.source_identity('training152-v1') and
            state['plan_sha256'] == ck.plan_identity() and state['runtime'] == ck.runtime() and
            state['dataset_sha256'] == dataset_id, 'training provenance')
    s = state['settings']
    validate_settings(s)
    require(expected_settings is None or ck.identity(s) == ck.identity(expected_settings), 'resume settings differ')
    step = state['step']
    require(integer(step, 0, s['updates']), 'training step')
    ids = state['train_ids']
    require(type(ids) is list and len(ids) == 1536 and ids == sorted(set(ids)) and
            all(type(i) is str and len(i) == 25 and i.startswith('b152-') and all(c in '0123456789abcdef' for c in i[5:]) for i in ids), 'train IDs')
    require(digest(canonical(ids)) == state['train_ids_sha256'] and (train_ids is None or ids == train_ids), 'train ID binding')
    vids = state['val_ids']
    require(type(vids) is list and len(vids) == len(set(vids)) == (8 if s['mode'] == 'diagnostic' else 256), 'validation count')
    require(all(type(i) is str and len(i) == 25 and i.startswith('b152-') and all(c in '0123456789abcdef' for c in i[5:]) for i in vids), 'validation IDs')
    require(digest(canonical(vids)) == state['val_ids_sha256'] and (val_ids is None or vids == val_ids), 'validation ID binding')
    if s['mode'] == 'diagnostic':
        require(vids == read_json(ROOT/'diagnostic-requests-v1.json')['val'], 'frozen diagnostic validation')
    else:
        require(vids == sorted(vids), 'full validation order')
    require(type(state['public_file_sha256']) is dict and set(state['public_file_sha256']) == {'train', 'val'} and
            (public_digests is None or state['public_file_sha256'] == public_digests), 'split file identity')
    model = ck.restore_model(state['config'], state['model'])
    require(ck.identity(state['model']) == state['model_sha256'], 'model digest')
    validate_optimizer(state['optimizer'], model, s, step)
    sampler = Sampler(ids, s['seed']+11)
    sampler.restore(state['sampler'], step*s['batch'])
    require(state['accumulation'] == {'pending_microbatches': 0, 'gradients_empty': True}, 'partial gradient accumulation')
    require(type(state['generators']) is dict and set(state['generators']) == {'time', 'noise'}, 'training random streams')
    for value in state['generators'].values():
        ck.validate_generator(value)
    ck.validate_rng(state['rng'])
    logs = state['training_log']
    require(type(logs) is list and len(logs) == step, 'training log length')
    for i, row in enumerate(logs, 1):
        require(type(row) is dict and set(row) == {'step', 'ids', 'weighted_loss', 'denominator', 'gradient_norm', 'noise_sha256', 'time_sha256', 'model_sha256'}, 'training log fields')
        require(row['step'] == i and len(row['ids']) == s['batch'] and set(row['ids']) <= set(ids) and row['denominator'] == 464544., 'training log batch')
        require(all(type(row[k]) in [int, float] and math.isfinite(row[k]) and row[k] >= 0 for k in ['weighted_loss', 'gradient_norm']), 'finite training metrics')
    if step:
        require(logs[-1]['model_sha256'] == state['model_sha256'], 'last update model binding')
    history = state['validation_history']
    expected_steps = list(range(0, step+1, s['val_every']))
    require(type(history) is list and [r['step'] for r in history] == expected_steps, 'validation schedule')
    for row in history:
        require(type(row) is dict and set(row) == {'step', 'ids', 'requests', 'strict_success', 'valid_RGB_clips', 'future_rgb_mae', 'model_sha256'}, 'validation fields')
        require(row['ids'] == vids and row['requests'] == row['valid_RGB_clips'] == len(vids) and integer(row['strict_success'], 0, len(vids)), 'validation denominators')
        require(type(row['future_rgb_mae']) is float and math.isfinite(row['future_rgb_mae']) and 0 <= row['future_rgb_mae'] <= 1, 'validation error')
        if row['step']:
            require(row['model_sha256'] == logs[row['step']-1]['model_sha256'], 'validation/update model binding')
    if step in expected_steps:
        require(history[-1]['model_sha256'] == state['model_sha256'], 'current validation model')
    best = state['best']
    require(type(best) is dict and set(best) == {'metrics', 'model', 'model_sha256'}, 'best checkpoint fields')
    require(best['metrics'] == min(history, key=best_key) and
            ck.identity(best['model']) == best['model_sha256'] == best['metrics']['model_sha256'], 'validation selection binding')
    ck.check_model(model, best['model'])
    expected_counts = {'train_forwards': step*4, 'backwards': step*4, 'optimizer_updates': step,
                       'validation_forwards': len(history)*math.ceil(len(vids)/s['micro'])*s['sampler_steps']}
    require(state['counters'] == expected_counts, 'training counters')
    return True

def selected_model(state, dataset_id, public_digests=None):
    validate_state(state, dataset_id, public_digests=public_digests)
    return ck.restore_model(state['config'], state['best']['model']).eval()

def run(data, val_data, s, stop_after=None, resume=None, checkpoint_callback=None):
    validate_settings(s)
    require(data.role == 'train' and val_data.role == 'val' and data.identity == val_data.identity, 'training/validation data roles')
    rows = data.public()
    pub = {r['id']: r for r in rows}
    ids = [r['id'] for r in rows]
    vrows = val_data.selected(s['val_selection'])
    vids = [r['id'] for r in vrows]
    end = s['updates'] if stop_after is None else stop_after
    require(integer(end, 0, s['updates']), 'absolute stop update')
    sampler = Sampler(ids, s['seed']+11)
    streams = generators(s['seed'])
    if resume is None:
        model = BoatFlow()
        opt = optimizer(model, s)
        step = 0
        counts = counter()
        history, logs, best = [], [], None
    else:
        validate_state(resume, data.identity, s, ids, vids, {split: data.index['public/'+split+'.jsonl']['sha256'] for split in ['train', 'val']})
        model = ck.restore_model(resume['config'], resume['model'])
        opt = optimizer(model, s)
        opt.load_state_dict(resume['optimizer'])
        step = resume['step']
        require(end >= step, 'training cannot rewind')
        sampler.restore(resume['sampler'], step*s['batch'])
        for name, stream in streams.items():
            stream.set_state(resume['generators'][name])
        history, logs, best, counts = [ck.clone(resume[k]) for k in ['validation_history', 'training_log', 'best', 'counters']]
        ck.restore_rng(resume['rng'])
    initial_counts = dict(counts)

    def snapshot():
        return capture(model, opt, data, val_data, s, step, sampler, streams, history, logs, best, counts, ids, vids)

    def validate_and_select():
        nonlocal best
        metrics = validation(model, val_data, vrows, s, counts, step)
        history.append(metrics)
        if best is None or best_key(metrics) < best_key(best['metrics']):
            best = {'metrics': ck.clone(metrics), 'model': ck.clone(model.state_dict()), 'model_sha256': metrics['model_sha256']}

    if resume is None:
        validate_and_select()
        if checkpoint_callback:
            checkpoint_callback(snapshot())
    while step < end:
        chosen = [pub[i] for i in sampler.next(s['batch'])]
        log = update(model, opt, data, chosen, s, streams, counts)
        step += 1
        logs.append({'step': step, **log})
        if step % s['val_every'] == 0:
            validate_and_select()
            if checkpoint_callback:
                checkpoint_callback(snapshot())
    state = snapshot()
    validate_state(state, data.identity, s, ids, vids, {split: data.index['public/'+split+'.jsonl']['sha256'] for split in ['train', 'val']})
    physical = {k: counts[k]-initial_counts[k] for k in counts}
    return state, physical
