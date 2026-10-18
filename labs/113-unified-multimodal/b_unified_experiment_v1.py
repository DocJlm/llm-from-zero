"""Original four-task tiny Transformer. Explicit commands; no downloads or cloud."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import os
import platform
import sys
import time
import traceback
import torch
from torch import nn
import torch.nn.functional as F
import data_eval_v1 as material

HERE = Path(__file__).resolve().parent
SOURCE = Path(__file__).resolve()
CONFIG = HERE/'b-experiment-v1.json'
TASKS = ['Q', 'R', 'G', 'E']
ANSWERS = ['red', 'green', 'blue', 'dim', 'bright', 'top_left', 'top_right', 'bottom_left', 'bottom_right', 'solid', 'checker']
WORDS = ['TASK_'+t for t in TASKS]+['BOI', 'EOI', 'OUTPUT', 'ANSWER', 'NOIMG', 'NULL']
WORDS += ['ASK_'+a for a in ['color', 'brightness', 'position', 'pattern']]
WORDS += ['COLOR_'+c for c in material.PALETTE]+['POS_'+p for p in material.POSITIONS]+['PAT_'+p for p in material.PATTERNS]
VOCAB = {word: i for i, word in enumerate(WORDS)}
Q_TEXT = {'Return only the square '+a+'.': a for a in ['color', 'brightness', 'position', 'pattern']}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seed_for(*parts):
    return int.from_bytes(hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).digest()[:8], 'big') % (2**63-1)


def configure(device='cpu'):
    if device not in ['cpu', 'cuda'] or (device == 'cuda' and not torch.cuda.is_available()):
        raise ValueError('unavailable or unsupported explicit device')
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if device == 'cuda':
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    return torch.device(device)


def setup():
    cfg = json.loads(CONFIG.read_text(encoding='utf-8'))
    data = HERE/cfg['data']
    if sha(data/'manifest.json') != cfg['data_manifest_sha256']:
        raise ValueError('frozen dataset identity mismatch')
    scenes, requests = material.load_data(data)
    return cfg, scenes, requests


def protocol(cfg):
    return {'schema': cfg['schema'], 'config_sha256': sha(CONFIG), 'model_code_sha256': sha(SOURCE),
            'data_code_sha256': sha(material.__file__), 'data_manifest_sha256': cfg['data_manifest_sha256'],
            'torch': str(torch.__version__), 'python': platform.python_version(),
            'condition_policy': cfg['condition_policy']}


def patchify(image):
    return image.reshape(8, 2, 8, 2, 3).permute(0, 2, 1, 3, 4).reshape(64, 12)


def unpatchify(patches):
    return patches.reshape(8, 8, 2, 2, 3).permute(0, 2, 1, 3, 4).reshape(16, 16, 3)


def source_pixels(image, representation):
    if not material.valid_rgb(image):
        raise ValueError('input must be 16x16x3 integer RGB')
    rgb = torch.tensor(image, dtype=torch.float32)
    if representation == 'brightness_blind':
        foreground = rgb.amax(-1)-rgb.amin(-1) >= 40
        if foreground.any():
            rgb[foreground] = rgb[foreground]*(200/rgb[foreground].max())
    elif representation != 'full':
        raise ValueError('unknown representation')
    return patchify(rgb/127.5-1)


def attention_mask(groups):
    index = torch.arange(len(groups), device=groups.device)
    return (index[None, :] <= index[:, None]) | ((groups[:, None] == groups[None, :]) & (groups[:, None] >= 0))


def encode(requests, scenes, representation, noisy=None, times=None, mode='full', overrides=None):
    """Consumes only task and input; targets/attributes/ID text are not features."""
    if mode not in ['full', 'no_image', 'no_text']:
        raise ValueError('unknown condition mode')
    tasks = {r['task'] for r in requests}
    if len(tasks) != 1 or not tasks <= set(TASKS):
        raise ValueError('homogeneous known-task batch required')
    task = next(iter(tasks))
    tensors, token_rows, group_rows, role_rows = [], [], [], []
    target_start = None
    for b, request in enumerate(requests):
        input_data = request['input']
        names, vectors, groups, roles = [], [], [], []

        def text(word):
            names.append(VOCAB[word]); vectors.append(torch.zeros(12)); groups.append(-1); roles.append(-1)

        def picture(patches, group, role):
            for patch in patches:
                names.append(0); vectors.append(patch); groups.append(group); roles.append(role)

        text('TASK_'+task)
        if task == 'G':
            condition = input_data['condition']
            if set(condition) != {'color', 'position', 'pattern'} or input_data['text'] != material.generation_text(condition):
                raise ValueError('generation input template mismatch')
            for word in ['COLOR_'+condition['color'], 'POS_'+condition['position'], 'PAT_'+condition['pattern']]:
                if word not in VOCAB:
                    raise ValueError('unknown generation condition')
                text('NULL' if mode == 'no_text' else word)
            text('BOI')
        else:
            if task == 'Q':
                if input_data['text'] not in Q_TEXT:
                    raise ValueError('unknown question template')
                attribute = Q_TEXT[input_data['text']]
            elif input_data['text'] != {'R': 'Reconstruct this image.', 'E': 'Toggle the square brightness; preserve everything else.'}[task]:
                raise ValueError('image task template mismatch')
            image = overrides[b] if overrides is not None else material.render(scenes[input_data['image_scene_id']])
            pixels = source_pixels(image, representation)
            text('NOIMG' if mode == 'no_image' else 'BOI')
            picture(torch.zeros_like(pixels) if mode == 'no_image' else pixels, 0, 0)
            text('EOI')
            if task == 'Q':
                text('NULL' if mode == 'no_text' else 'ASK_'+attribute)
                text('ANSWER')
            else:
                text('OUTPUT'); text('BOI')
        if task != 'Q':
            if noisy is None or noisy.shape != (len(requests), 64, 12):
                raise ValueError('target noise block missing or mis-shaped')
            target_start = len(names)
            picture(noisy[b], 1, 1)
        tensors.append(torch.stack(vectors))
        token_rows.append(names); group_rows.append(groups); role_rows.append(roles)
    if any(g != group_rows[0] for g in group_rows):
        raise ValueError('layout mismatch')
    return {'task': task, 'tokens': torch.tensor(token_rows, dtype=torch.long),
            'images': torch.stack(tensors), 'groups': torch.tensor(group_rows[0]),
            'roles': torch.tensor(role_rows[0]), 'times': torch.zeros(len(requests)) if times is None else times.float()/999,
            'target_start': target_start}


class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        d = cfg['width']; self.heads = cfg['heads']
        self.norm1 = nn.LayerNorm(d); self.qkv = nn.Linear(d, d*3); self.proj = nn.Linear(d, d)
        self.norm2 = nn.LayerNorm(d)
        self.mlp = nn.Sequential(nn.Linear(d, cfg['ffn_width']), nn.GELU(), nn.Linear(cfg['ffn_width'], d))

    def forward(self, x, allow):
        b, length, d = x.shape
        qkv = self.qkv(self.norm1(x)).reshape(b, length, 3, self.heads, d//self.heads).permute(2, 0, 3, 1, 4)
        q, k, v = qkv.unbind(0)
        scores = (q @ k.transpose(-2, -1))/math.sqrt(d//self.heads)
        weights = scores.masked_fill(~allow[None, None], float('-inf')).softmax(-1)
        values = (weights @ v).transpose(1, 2).reshape(b, length, d)
        x = x+self.proj(values)
        return x+self.mlp(self.norm2(x))


class Core(nn.Module):
    def __init__(self, cfg):
        super().__init__(); d = cfg['width']
        self.text = nn.Embedding(len(VOCAB), d)
        self.position = nn.Embedding(cfg['max_positions'], d)
        self.image = nn.Linear(12, d)
        self.kind = nn.Embedding(2, d)
        self.time = nn.Sequential(nn.Linear(16, d), nn.SiLU(), nn.Linear(d, d))
        self.blocks = nn.ModuleList([Block(cfg) for _ in range(cfg['layers'])])
        self.norm = nn.LayerNorm(d); self.text_head = nn.Linear(d, len(ANSWERS)); self.image_head = nn.Linear(d, 12)

    def forward(self, batch, return_hidden=False):
        device = self.text.weight.device
        tokens, images, groups, roles, times = [batch[k].to(device) for k in ['tokens','images','groups','roles','times']]
        x = self.text(tokens)
        visual = self.image(images)+self.kind(roles.clamp_min(0))[None]
        x = torch.where((groups >= 0)[None, :, None], visual, x)
        if batch['target_start'] is not None:
            angles = times[:, None]*math.pi*torch.arange(1, 9, device=device)[None]
            embed = self.time(torch.cat([angles.sin(), angles.cos()], -1))
            x = x+(roles == 1)[None, :, None]*embed[:, None, :]
        x = x+self.position(torch.arange(x.shape[1], device=device))[None]
        allow = attention_mask(groups)
        for block in self.blocks:
            x = block(x, allow)
        hidden = self.norm(x)
        output = self.text_head(hidden[:, -1]) if batch['task'] == 'Q' else self.image_head(hidden[:, batch['target_start']:])
        return (output, hidden) if return_hidden else output


class TinyUnified(nn.Module):
    def __init__(self, cfg, sharing, seed):
        super().__init__()
        torch.manual_seed(seed)
        base = Core(cfg)
        if sharing == 'shared':
            self.cores = nn.ModuleDict({'shared': base})
        elif sharing == 'separate':
            self.cores = nn.ModuleDict({task: copy.deepcopy(base) for task in TASKS})
        else:
            raise ValueError('unknown sharing mode')
        self.sharing = sharing

    def forward(self, batch, return_hidden=False):
        core = self.cores['shared'] if self.sharing == 'shared' else self.cores[batch['task']]
        return core(batch, return_hidden)


def alpha_schedule(cfg):
    return torch.cumprod(1-torch.linspace(cfg['beta_start'], cfg['beta_end'], cfg['diffusion_steps'], dtype=torch.float32), 0)


def optimizer(model, cfg):
    return torch.optim.AdamW(model.parameters(), lr=cfg['learning_rate'], betas=tuple(cfg['betas']), weight_decay=cfg['weight_decay'])


def training_batch(cfg, requests, scenes, profile, step):
    task = cfg['task_cycle'][step % 4]
    pool = [r for r in requests if r['split'] == 'train' and r['task'] == task]
    gen = torch.Generator().manual_seed(seed_for('train', profile['seed'], step))
    indices = torch.randint(len(pool), (cfg['global_batch'],), generator=gen).tolist()
    selected = [pool[i] for i in indices]
    if task == 'Q':
        batch = encode(selected, scenes, profile['representation'])
        target = torch.tensor([ANSWERS.index(r['target']['answer']) for r in selected], dtype=torch.long)
    else:
        x0 = torch.stack([patchify(torch.tensor(material.render(scenes[r['target']['scene_id']]), dtype=torch.float32)/127.5-1) for r in selected])
        t = torch.randint(cfg['diffusion_steps'], (len(selected),), generator=gen)
        noise = torch.randn(x0.shape, generator=gen)
        a = alpha_schedule(cfg)[t, None, None]
        batch = encode(selected, scenes, profile['representation'], a.sqrt()*x0+(1-a).sqrt()*noise, t)
        target = noise
    return batch, target, [r['request_id'] for r in selected]


def slice_batch(batch, start, end):
    return {k: (v[start:end] if k in ['tokens','images','times'] else v) for k, v in batch.items()}


def gradients(model, cfg, batch, target, micro_batch):
    if micro_batch < 1 or cfg['global_batch'] % micro_batch:
        raise ValueError('microbatch must divide frozen global batch')
    model.zero_grad(set_to_none=True)
    size = len(target); device = next(model.parameters()).device
    losses = []
    for start in range(0, size, micro_batch):
        end = min(start+micro_batch, size)
        predicted = model(slice_batch(batch, start, end))
        expected = target[start:end].to(device)
        loss = F.cross_entropy(predicted, expected) if batch['task'] == 'Q' else F.mse_loss(predicted, expected)
        loss = loss*cfg['task_loss_weights'][batch['task']]
        (loss*((end-start)/size)).backward()
        losses.append(float(loss.detach())*(end-start)/size)
    return sum(losses)


def update(model, opt, cfg, requests, scenes, profile, step):
    batch, target, ids = training_batch(cfg, requests, scenes, profile, step)
    value = gradients(model, cfg, batch, target, profile['micro_batch'])
    if not math.isfinite(value):
        raise ValueError('nonfinite loss before update')
    norm = torch.nn.utils.clip_grad_norm_(model.parameters(), cfg['clip_norm'], error_if_nonfinite=True)
    opt.step()
    return {'step': step+1, 'task': batch['task'], 'loss': value, 'pre_clip_norm': float(norm), 'request_ids': ids}


def atomic_tensor(path, state):
    path = Path(path); temporary = path.with_suffix(path.suffix+'.tmp')
    if path.exists() or temporary.exists() or path.with_suffix(path.suffix+'.sha256').exists():
        raise FileExistsError(path)
    torch.save(state, temporary)
    os.replace(temporary, path)
    path.with_suffix(path.suffix+'.sha256').write_text(sha(path)+'\n', encoding='ascii')


def checkpoint(path, model, opt, cfg, profile, next_step):
    atomic_tensor(path, {'model': model.state_dict(), 'optimizer': opt.state_dict(), 'next_step': next_step,
                        'rng_cpu': torch.get_rng_state(), 'profile': dict(profile), 'protocol': protocol(cfg)})


def read_checkpoint(path, cfg):
    path = Path(path)
    expected = path.with_suffix(path.suffix+'.sha256').read_text(encoding='ascii').strip()
    if sha(path) != expected:
        raise ValueError('checkpoint SHA mismatch')
    state = torch.load(path, weights_only=True, map_location='cpu')
    if state['protocol'] != protocol(cfg):
        raise ValueError('checkpoint protocol mismatch')
    if not 0 <= state['next_step'] <= cfg['total_updates']:
        raise ValueError('invalid checkpoint update')
    return state


def restore(path, model, opt, cfg, profile):
    state = read_checkpoint(path, cfg)
    if state['profile'] != profile:
        raise ValueError('resume profile mismatch')
    model.load_state_dict(state['model']); opt.load_state_dict(state['optimizer'])
    torch.set_rng_state(state['rng_cpu'])
    return state['next_step']


def train(args, cfg, scenes, requests, output):
    profile = dict(sharing=args.sharing, representation=args.representation, seed=args.seed,
                   micro_batch=args.micro_batch, device=args.device)
    if not 1 <= args.updates <= cfg['total_updates']:
        raise ValueError('updates must be a positive total within the frozen plan')
    if args.micro_batch < 1 or cfg['global_batch'] % args.micro_batch:
        raise ValueError('microbatch must divide global batch')
    model = TinyUnified(cfg, args.sharing, args.seed).to(args.device); opt = optimizer(model, cfg)
    start = restore(args.resume, model, opt, cfg, profile) if args.resume else 0
    if start >= args.updates:
        raise ValueError('resume must advance the saved update')
    material.dump(output/'run.json', {'profile': profile, 'protocol': protocol(cfg), 'target_updates': args.updates,
                                    'start_update': start, 'parameters': sum(p.numel() for p in model.parameters()),
                                    'parent_checkpoint': str(args.resume) if args.resume else None})
    for step in range(start, args.updates):
        began = time.perf_counter()
        result = update(model, opt, cfg, requests, scenes, profile, step)
        if args.device == 'cuda':
            torch.cuda.synchronize()
        result['elapsed_seconds_this_update'] = time.perf_counter()-began
        with (output/'updates.jsonl').open('a', encoding='utf-8') as file:
            file.write(json.dumps(result, allow_nan=False)+'\n')
        if (step+1) % cfg['save_every'] == 0 or step+1 == args.updates:
            checkpoint(output/f'step-{step+1:06}.pt', model, opt, cfg, profile, step+1)
    material.dump(output/'completion.json', {'status': 'completed_requested_updates', 'next_step': args.updates,
                                            'optimizer_calls_this_run': args.updates-start,
                                            'full_planned_training': args.updates == cfg['total_updates']})


def ddim(initial, schedule, steps, predict):
    if not 1 <= steps <= len(schedule):
        raise ValueError('sampling steps outside schedule')
    times = torch.linspace(len(schedule)-1, 0, steps).round().long().tolist()
    if len(set(times)) != len(times):
        raise ValueError('sampling schedule contains duplicates')
    z = initial
    for index, timestep in enumerate(times):
        a = schedule[timestep].to(z.device)
        previous = schedule[times[index+1]].to(z.device) if index+1 < len(times) else z.new_tensor(1.)
        epsilon = predict(z, timestep)
        clean = (z-(1-a).sqrt()*epsilon)/a.sqrt()
        z = previous.sqrt()*clean+(1-previous).sqrt()*epsilon
    return z, times


@torch.no_grad()
def predict_one(model, cfg, scenes, request, representation, steps, mode='full', override=None):
    if request['task'] == 'Q':
        batch = encode([request], scenes, representation, mode=mode, overrides=[override] if override is not None else None)
        logits = model(batch)
        return {'answer': ANSWERS[int(logits.argmax(-1))]}, None
    gen = torch.Generator().manual_seed(seed_for('sample', request['split'], request['request_id'], request.get('sample_seed', cfg['sample_seed'])))
    initial = torch.randn(1, 64, 12, generator=gen)
    def predict(z, t):
        batch = encode([request], scenes, representation, noisy=z, times=torch.tensor([t]), mode=mode)
        return model(batch).cpu()
    raw, times = ddim(initial, alpha_schedule(cfg), steps, predict)
    raw_rgb = (unpatchify(raw[0])+1)*127.5
    if not torch.isfinite(raw_rgb).all():
        raise ValueError('nonfinite image before RGB conversion')
    image = raw_rgb.round().clamp(0, 255).to(torch.uint8).tolist()
    return {'image': image, 'float_out_of_range_fraction': float(((raw_rgb < 0) | (raw_rgb > 255)).float().mean()),
            'model_calls': len(times)}, raw_rgb


def inference_model(path, cfg, device):
    state = read_checkpoint(path, cfg); profile = state['profile']
    model = TinyUnified(cfg, profile['sharing'], profile['seed']).to(device)
    model.load_state_dict(state['model']); model.eval()
    return model, state


def sample(args, cfg, scenes, requests, output):
    model, state = inference_model(args.checkpoint, cfg, args.device)
    chosen = [r for r in requests if r['split'] == args.split]
    if args.limit_per_task is not None:
        if args.limit_per_task < 1:
            raise ValueError('limit must be positive')
        chosen = [r for task in TASKS for r in [x for x in chosen if x['task'] == task][:args.limit_per_task]]
    raw_dir = output/'raw'; raw_dir.mkdir()
    predictions = []
    for r in chosen:
        try:
            value, raw = predict_one(model, cfg, scenes, r, state['profile']['representation'], args.sampling_steps, args.condition_mode)
            row = {'request_id': r['request_id'], 'status': 'ok', **value}
            if raw is not None:
                filename = hashlib.sha256(r['request_id'].encode()).hexdigest()+'.pt'
                atomic_tensor(raw_dir/filename, {'raw_RGB': raw, 'request_id': r['request_id']})
                row['raw_file'] = 'raw/'+filename; row['raw_sha256'] = sha(raw_dir/filename)
        except Exception as error:
            row = {'request_id': r['request_id'], 'status': 'error', 'reason': repr(error)}
        predictions.append(row)
        with (output/'predictions.jsonl').open('a', encoding='utf-8') as file:
            file.write(json.dumps(row, allow_nan=False)+'\n')
    metrics = material.evaluate(scenes, requests, predictions, args.split)
    material.dump(output/'metrics.json', metrics)
    metadata = {'protocol': protocol(cfg), 'profile': state['profile'], 'inference_device': args.device,
                'checkpoint': str(Path(args.checkpoint).resolve()), 'checkpoint_sha256': sha(args.checkpoint),
                'next_step': state['next_step'], 'split': args.split, 'sample_steps': args.sampling_steps,
                'sample_seed': cfg['sample_seed'], 'condition_mode': args.condition_mode,
                'complete_request_plan': args.limit_per_task is None, 'requests_selected': len(chosen),
                'predictions_sha256': sha(output/'predictions.jsonl'), 'metrics_sha256': sha(output/'metrics.json')}
    material.dump(output/'sample.json', metadata)


def selection_key(metrics, step):
    scores = [metrics['tasks'][task]['success_rate_all'] for task in ['Q', 'G', 'E']]
    reconstruction = metrics['tasks']['R']['mse_mean_given_format']
    if reconstruction is None:
        raise ValueError('no valid reconstruction outputs')
    return (min(scores), sum(scores)/3, -reconstruction, -step)


def load_candidate(directory, cfg):
    directory = Path(directory)
    m = json.loads((directory/'sample.json').read_text(encoding='utf-8'))
    if m['protocol'] != protocol(cfg) or m['split'] != 'validation' or not m['complete_request_plan']:
        raise ValueError('noncanonical validation candidate')
    if m['sample_steps'] != cfg['sample_steps'] or m['condition_mode'] != 'full' or m['sample_seed'] != cfg['sample_seed']:
        raise ValueError('sampling protocol differs')
    if m['requests_selected'] != 672:
        raise ValueError('incomplete validation requests')
    if sha(directory/'predictions.jsonl') != m['predictions_sha256'] or sha(directory/'metrics.json') != m['metrics_sha256']:
        raise ValueError('prediction or metric SHA mismatch')
    if sha(m['checkpoint']) != m['checkpoint_sha256']:
        raise ValueError('checkpoint SHA mismatch')
    state = read_checkpoint(m['checkpoint'], cfg)
    if state['profile'] != m['profile'] or state['next_step'] != m['next_step']:
        raise ValueError('checkpoint identity differs from run')
    metrics = json.loads((directory/'metrics.json').read_text(encoding='utf-8'))
    if metrics['split'] != 'validation' or metrics['requests'] != 672 or metrics['predictions_received'] != 672:
        raise ValueError('metric coverage mismatch')
    if m['next_step'] < cfg['save_every'] or m['next_step'] % cfg['save_every']:
        raise ValueError('checkpoint outside frozen validation schedule')
    _, scenes, requests = setup()
    predictions = material.read_lines(directory/'predictions.jsonl')
    expected_ids = {r['request_id'] for r in requests if r['split'] == 'validation'}
    if len(predictions) != 672 or {r['request_id'] for r in predictions} != expected_ids:
        raise ValueError('actual prediction coverage mismatch')
    if material.evaluate(scenes, requests, predictions, 'validation') != metrics:
        raise ValueError('saved metrics differ from predictions')
    return m, metrics


def select(args, cfg, output):
    candidates = []
    comparison_identity = None
    for path in args.runs:
        metadata, metrics = load_candidate(path, cfg)
        current = (metadata['profile'], metadata['inference_device'])
        if comparison_identity is not None and current != comparison_identity:
            raise ValueError('cannot select across training profiles or inference devices')
        comparison_identity = current
        candidates.append({'run': str(Path(path).resolve()), 'checkpoint': metadata['checkpoint'],
                           'checkpoint_sha256': metadata['checkpoint_sha256'], 'step': metadata['next_step'],
                           'key': selection_key(metrics, metadata['next_step']), 'tasks': metrics['tasks']})
    best = max(candidates, key=lambda c: c['key'])
    material.dump(output/'selection.json', {'rule': cfg['selection'], 'chosen': best, 'all_candidates': candidates,
                                          'profile': comparison_identity[0], 'protocol': protocol(cfg)})


def mixed(args, cfg, scenes, output):
    model, state = inference_model(args.checkpoint, cfg, args.device)
    conditions = [dict(color='red', position='top_left', pattern='solid'), dict(color='blue', position='bottom_right', pattern='checker')]
    segments = []; truth_available = 0; correct = 0; image_successes = 0
    for index, condition in enumerate(conditions):
        request = {'request_id': f'mixed/{index}', 'split': 'mixed_control', 'task': 'G', 'sample_seed': [11,29][index],
                   'input': {'condition': condition, 'text': material.generation_text(condition)}}
        generated, raw = predict_one(model, cfg, scenes, request, state['profile']['representation'], args.sampling_steps)
        slot = 'image-'+str(index)
        atomic_tensor(output/(slot+'-raw.pt'), {'raw_RGB': raw})
        image = generated['image']; parsed = material.parse_square(image)
        legal = parsed['valid'] and all(parsed[k] == v for k, v in condition.items())
        image_successes += int(legal)
        segments.append({'kind': 'image', 'slot': slot, 'condition': condition, 'image': image, 'parsed': parsed,
                         'pixel_sha256': material.pixel_hash(image), 'condition_success': legal,
                         'float_out_of_range_fraction': generated['float_out_of_range_fraction']})
        for attribute in ['color', 'brightness', 'position', 'pattern']:
            q = {'task': 'Q', 'input': {'image_scene_id': slot, 'text': 'Return only the square '+attribute+'.'}}
            answer, _ = predict_one(model, cfg, scenes, q, state['profile']['representation'], args.sampling_steps, override=image)
            truth = parsed[attribute] if parsed['valid'] else None
            truth_available += int(truth is not None); correct += int(truth is not None and answer['answer'] == truth)
            segments.append({'kind': 'text', 'ref': slot, 'attribute': attribute, 'answer': answer['answer'],
                             'input_pixel_sha256': material.pixel_hash(image), 'truth': truth,
                             'correct': truth is not None and answer['answer'] == truth})
    material.dump(output/'mixed.json', {'protocol': 'explicit-G-then-Q-on-generated-RGB-v1', 'segments': segments,
                                     'image_requests': 2, 'condition_successes': image_successes, 'text_requests': 8,
                                     'truth_available': truth_available, 'correct': correct,
                                     'correct_per_all_text_requests': correct/8,
                                     'accuracy_given_parseable_image': correct/truth_available if truth_available else None,
                                     'boundary': 'orchestration, not autonomous mixed-sequence decoding',
                                     'checkpoint_sha256': sha(args.checkpoint), 'sample_steps': args.sampling_steps})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    t = sub.add_parser('train'); t.add_argument('--sharing', choices=['shared','separate'], required=True)
    t.add_argument('--representation', choices=['full','brightness_blind'], required=True)
    t.add_argument('--seed', type=int, required=True); t.add_argument('--updates', type=int, required=True)
    t.add_argument('--micro-batch', type=int, default=2); t.add_argument('--resume')
    s = sub.add_parser('sample'); s.add_argument('--checkpoint', required=True); s.add_argument('--split', choices=['validation','test'], required=True)
    s.add_argument('--sampling-steps', type=int, default=32); s.add_argument('--limit-per-task', type=int)
    s.add_argument('--condition-mode', choices=['full','no_image','no_text'], default='full')
    choose = sub.add_parser('select'); choose.add_argument('--runs', nargs='+', required=True)
    mix = sub.add_parser('mixed'); mix.add_argument('--checkpoint', required=True); mix.add_argument('--sampling-steps', type=int, default=32)
    for command in [t, s, choose, mix]:
        command.add_argument('--output', type=Path, required=True)
        command.add_argument('--device', choices=['cpu','cuda'], default='cpu')
    args = parser.parse_args(); args.output.mkdir(parents=True, exist_ok=False)
    try:
        configure(args.device); cfg, scenes, requests = setup()
        if args.command == 'train': train(args, cfg, scenes, requests, args.output)
        elif args.command == 'sample': sample(args, cfg, scenes, requests, args.output)
        elif args.command == 'select': select(args, cfg, args.output)
        else: mixed(args, cfg, scenes, args.output)
    except Exception:
        material.dump(args.output/'failure.json', {'error': traceback.format_exc(), 'command': args.command})
        raise
    print(json.dumps({'command': args.command, 'output': str(args.output), 'status': 'finished'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
