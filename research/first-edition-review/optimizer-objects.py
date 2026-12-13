"""Rebuild the course example from measured gradients and tensor updates (offline CPU)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parents[2]
STEM = 'self-internlm-20261214'
SOURCE = ROOT/'research/reading'/(STEM+'-optimizer.py')
PRIOR = ROOT/'research/manifests'/(STEM+'.json')
OUT = ROOT/'docs/.vitepress/theme/data/optimizer-objects.json'


def digest(data):
    return sha256(data).hexdigest()


def measure(module, scenario):
    torch = module['torch']
    torch.manual_seed(23)
    torch.set_num_threads(1)
    cfg = module['LlamaConfig'](hidden_size=64, num_attention_heads=16, num_key_value_heads=1,
                                intermediate_size=128, num_hidden_layers=2, max_position_embeddings=64,
                                vocab_size=40, tie_word_embeddings=False, use_cache=False, attn_implementation='eager')
    ids = torch.tensor([[1, 9, 14, 16, 32, 27, 2]])
    model = module['attach'](module['LlamaForCausalLM'](cfg).float().cpu().train())
    original = module['params'](model)
    optimizer = torch.optim.SGD(original, lr=0.01)
    first = module['step'](model, optimizer, ids)
    assert first == {'active_with_nonzero_grad': 8, 'active_changed': 8}
    if scenario != 'keep':
        model = module['attach'](model)
    if scenario == 'rebuild':
        optimizer = torch.optim.SGD(module['params'](model), lr=0.01)
    optimizer.zero_grad(set_to_none=True)
    model.zero_grad(set_to_none=True)
    group = {id(p) for g in optimizer.param_groups for p in g['params']}
    assert len(group) == 16
    current = {}
    for name, tensor in model.named_parameters():
        if not tensor.requires_grad:
            continue
        match = re.search(r'\.layers\.(\d+)\.self_attn\.([qkvo])_proj\.lora_([AB])\.default\.weight$', name)
        assert match, name
        key = ''.join(match.groups())
        assert key not in current
        current[key] = tensor
    assert len(current) == 16 and sum(p.numel() for p in current.values()) == 6272
    common = len(set(map(id, original)) & set(map(id, current.values())))
    assert common == (16 if scenario == 'keep' else 0)
    # Reset dropout just before the comparison, including the two reattachment trials.
    torch.manual_seed(31)
    loss = model(input_ids=ids, labels=ids).loss
    assert torch.isfinite(loss)
    loss.backward()
    before = {k:p.detach().clone() for k,p in current.items()}
    grads = {k:p.grad.detach().clone() for k,p in current.items()}
    optimizer.step()
    rows = []
    for key, param in sorted(current.items()):
        grad = grads[key]
        tracked = id(param) in group
        goal = before[key].clone()
        if tracked:
            goal.add_(grad, alpha=-0.01)
        assert torch.isfinite(grad).all() and torch.equal(goal, param.detach())
        rows.append(dict(key=key, tracked=tracked, shape=list(param.shape),
                         gradient=grad.abs().max().item(), change=(param.detach()-before[key]).abs().max().item()))
    def checksum(values):
        return digest(b''.join(values[k].numpy().tobytes() for k in sorted(values)))
    return dict(scenario=scenario, before=checksum(before), gradients=checksum(grads), rows=rows)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    prior = json.loads(PRIOR.read_bytes())['parameters']['optimizer_experiment']
    assert digest(SOURCE.read_bytes()) == prior['script']
    module = runpy.run_path(str(SOURCE))
    versions = {k:module[k].__version__ for k in ['torch', 'transformers', 'peft', 'accelerate']}
    assert all(prior['versions'][k] == v for k,v in versions.items())
    trials = [measure(module, s) for s in ('keep', 'stale', 'rebuild')]
    assert trials[1]['before'] == trials[2]['before']
    assert trials[1]['gradients'] == trials[2]['gradients']
    totals = [(sum(r['tracked'] for r in t['rows']), sum(r['gradient'] > 0 for r in t['rows']),
               sum(r['change'] > 0 for r in t['rows'])) for t in trials]
    assert totals == [(16,16,16), (0,8,0), (16,8,8)]
    report = dict(source=prior['script'], driver=digest(Path(__file__).read_bytes()), versions=versions,
                  initial_seed=23, comparison_seed=31, learning_rate=0.01, trials=trials)
    raw = (json.dumps(report, indent=2)+'\n').encode()
    if args.write:
        OUT.write_bytes(raw)
    else:
        assert OUT.read_bytes() == raw
    print(totals, digest(raw))


if __name__ == '__main__':
    main()
