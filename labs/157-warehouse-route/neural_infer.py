"""Portable input-only inference. No training, generator, environment or grader imports."""
import argparse
from pathlib import Path
import torch
from neural_model import ARCH, VOCAB, RouteNet, generate, state_hash
from neural_state import load_state
from route_io import content_hash, read_jsonl, unique_tasks, write_json, write_jsonl


def load_model(path):
    bundle = load_state(path)
    if bundle.get('format') != 'warehouse-model-v1' or bundle['architecture'] != ARCH or bundle['vocabulary'] != list(VOCAB):
        raise ValueError('model contract')
    if state_hash(bundle['model']) != bundle['model_hash']: raise ValueError('model digest')
    model = RouteNet(); model.load_state_dict(bundle['model'], strict=True); model.eval()
    return model, bundle


def infer(model, tasks):
    unique_tasks(tasks); responses = []
    for task in tasks:
        result = generate(model, task, greedy=True)
        responses.append({'id': task['id'], 'input_hash': content_hash(task), 'status': 'ok', 'actions': result['actions']})
    return responses


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--model', required=True); p.add_argument('--inputs', required=True); p.add_argument('--out', required=True)
    a = p.parse_args(); out = Path(a.out)
    if out.exists(): p.error('output must not exist')
    torch.set_num_threads(2); torch.use_deterministic_algorithms(True)
    model, bundle = load_model(a.model); tasks = read_jsonl(a.inputs)
    responses = infer(model, tasks)
    write_jsonl(out/'responses.jsonl', responses)
    write_json(out/'inference.json', {'tasks': len(tasks), 'model_hash': bundle['model_hash'], 'selection': bundle['selection'],
               'greedy': True, 'calls': dict(model.calls), 'truth_access': False, 'policy': 'route proposal ends at STOP or task budget'})
