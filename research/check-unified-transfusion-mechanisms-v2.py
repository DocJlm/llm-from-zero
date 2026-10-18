"""Original, finite CPU examples; not an implementation of the paper's model."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import math
import platform
import traceback
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/unified-transfusion-mechanism-check-v2.json'
assert not OUT.exists(), 'Preserve previous run evidence'
INPUT = ROOT / 'research/unified-transfusion-mechanism-inputs-v1.json'
spec = json.loads(INPUT.read_text(encoding='utf-8'))
torch.set_num_threads(1)
torch.set_default_dtype(torch.float64)
results = []


def close(a, b):
    torch.testing.assert_close(torch.as_tensor(a), torch.as_tensor(b), rtol=0, atol=1e-10)


def record(name, fn):
    try:
        results.append({'name': name, 'passed': True, 'observed': fn()})
    except Exception:
        results.append({'name': name, 'passed': False, 'error': traceback.format_exc()})


def patchify(x, k):
    h, w, c = x.shape
    return x.reshape(h // k, k, w // k, k, c).permute(0, 2, 1, 3, 4).reshape(-1, k*k*c)


def patches():
    x = torch.arange(32*32*8).reshape(32, 32, 8)
    observations = []
    for k, count in zip(spec['layout']['patch_sides'], [1024, 256, 64, 16]):
        p = patchify(x, k)
        assert list(p.shape) == [count, 8*k*k]
        inverse = p.reshape(32//k, 32//k, k, k, 8).permute(0, 2, 1, 3, 4).reshape_as(x)
        assert torch.equal(inverse, x)
        observations.append({'k': k, 'shape': list(p.shape), 'scalar_count': p.numel()})
    expected_first = list(range(16)) + list(range(256, 272))
    assert patchify(x, 2)[0].tolist() == expected_first
    return {'layouts': observations, 'first_2x2_patch': expected_first, 'proves': 'reordering only'}


def epsilon_target():
    x0, eps = torch.tensor(spec['x0'], dtype=torch.float64), torch.tensor(spec['epsilon'])
    a = spec['alpha_bar']
    xt = math.sqrt(a)*x0 + math.sqrt(1-a)*eps
    close(xt, spec['expected_xt'])
    recovered = (xt-math.sqrt(1-a)*eps)/math.sqrt(a)
    close(recovered, x0)
    wrong = xt-eps
    assert not torch.allclose(wrong, x0)
    amplification = math.sqrt((1-.01)/.01)
    close(amplification*.1, math.sqrt(99)/10)
    return {'xt': xt.tolist(), 'recovered': recovered.tolist(), 'wrong_direct_subtraction': wrong.tolist(),
            'x0_error_from_epsilon_error_0_1_at_alpha_0_01': amplification*.1}


def time_and_information():
    epsilons = [(.8-math.sqrt(a))/math.sqrt(1-a) for a in [.64, .36]]
    close(epsilons, [0., .25])
    accuracy = {}
    for a in [1., .5, 0.]:
        buckets = {}
        for label in [-1, 1]:
            for noise in [-1, 1]:
                key = round(math.sqrt(a)*label + math.sqrt(1-a)*noise, 10)
                counts = buckets.setdefault(key, {-1: 0, 1: 0})
                counts[label] += 1
        accuracy[str(a)] = sum(max(v.values()) for v in buckets.values())/4
    assert accuracy == {'1.0': 1., '0.5': .75, '0.0': .5}
    return {'same_x0_and_xt_different_epsilon': epsilons, 'discrete_noise_Bayes_accuracy': accuracy,
            'boundary': 'finite analogy, not Gaussian noise or a measured captioning model'}


def attention():
    doc, image = spec['packed_document_ids'], spec['image_ids']
    n = len(doc)
    allowed = torch.tensor([[doc[i] == doc[j] and (j <= i or (image[i] >= 0 and image[i] == image[j]))
                             for j in range(n)] for i in range(n)])
    actual = [torch.where(row)[0].tolist() for row in allowed]
    assert actual == spec['expected_allowed_keys']
    weights = allowed.double()/allowed.sum(-1, keepdim=True)
    values = torch.arange(n).double()
    changed = values.clone()
    changed[5] += 100
    output = weights @ (weights @ values)
    perturbed = weights @ (weights @ changed)
    close(output[:5], perturbed[:5])
    assert abs(float(output[7]-perturbed[7])) > 1
    changed_second = values.clone()
    changed_second[10:] += 100
    close(output[:10], (weights @ (weights @ changed_second))[:10])
    wrong = torch.tensor([[doc[i] == doc[j] and (j <= i or (image[i] >= 0 and image[j] >= 0))
                          for j in range(n)] for i in range(n)])
    ww = wrong.double()/wrong.sum(-1, keepdim=True)
    leak = float((ww @ (ww @ changed))[2]-(ww @ (ww @ values))[2])
    assert leak > 1
    return {'allowed_keys': actual, 'two_layer_future_invariance': True,
            'second_document_isolated': True, 'wrong_all_images_rule_leak_at_first_image': leak}


def routing():
    items = spec['route_inputs']
    image_positions = [i for i, item in enumerate(items) if item.startswith('image')]
    pairs = [(i, i+1) for i in range(len(items)-1)
             if i not in image_positions and i+1 not in image_positions]
    assert [list(p) for p in pairs] == spec['expected_ce_pairs']
    assert image_positions == spec['expected_image_positions']
    logits = torch.tensor(spec['ce_logits'], dtype=torch.float64, requires_grad=True)
    targets = torch.tensor(spec['ce_targets'])
    loss = F.cross_entropy(logits, targets)
    manual = sum(math.log(sum(math.exp(z) for z in row))-row[target]
                 for row, target in zip(spec['ce_logits'], spec['ce_targets']))/2
    close(loss.detach(), manual)
    loss.backward()
    expected = logits.detach().softmax(-1)
    expected[range(2), targets] -= 1
    close(logits.grad, expected/2)
    pred = torch.tensor(spec['epsilon_prediction'], requires_grad=True)
    mse = ((pred-torch.tensor(spec['epsilon']))**2).mean()
    mse.backward()
    close(pred.grad, spec['expected_epsilon_gradient'])
    return {'ce_pairs': pairs, 'image_positions': image_positions, 'ce': float(loss.detach()),
            'image_mse': float(mse.detach()), 'image_gradient': pred.grad.tolist(),
            'boundary': 'original route; does not reconstruct undisclosed EOI-label implementation'}


def denominators():
    errors = [torch.tensor([1., 1.]), torch.tensor([9., 9., 9., 9.])]
    by_image = torch.stack([v.mean() for v in errors]).mean()
    by_coordinate = torch.cat(errors).mean()
    close(by_image, 5.)
    close(by_coordinate, 19/3)
    fixed = torch.tensor([1., 4., 9., 16.])
    close(fixed.mean(), fixed.reshape(2, 2).mean())
    wrong_2 = fixed.reshape(2, 2).sum(-1).mean()
    wrong_1 = fixed.reshape(1, 4).sum(-1).mean()
    close(wrong_2, 15.)
    close(wrong_1, 30.)
    theta = torch.tensor(.2, requires_grad=True)
    ce = F.softplus(-theta)
    im = ((theta-torch.tensor([1., -1.]))**2).mean()
    gce = torch.autograd.grad(ce, theta, retain_graph=True)[0]
    gim = torch.autograd.grad(im, theta, retain_graph=True)[0]
    joint = torch.autograd.grad(ce+spec['lambda']*im, theta)[0]
    close(gce, -1/(1+math.exp(.2)))
    close(gim, .4)
    close(joint, gce+5*gim)
    theta2 = torch.tensor(.2, requires_grad=True)
    duplicate = ((theta2-torch.tensor([1., -1., 1., -1.]))**2).mean()
    close(torch.autograd.grad(duplicate, theta2)[0], gim)
    return {'image_mean': float(by_image), 'coordinate_mean': float(by_coordinate),
            'fixed_image_mean': float(fixed.mean()), 'wrong_patch_reductions': [float(wrong_2), float(wrong_1)],
            'ce_gradient': float(gce), 'image_gradient': float(gim), 'combined_gradient': float(joint),
            'optimizer_calls': 0, 'boundary': 'original mean convention, not verified official reduction'}


def state_and_cache():
    prefix = ['text0', 'text1', 'BOI']
    block = [4., 3., 2., 1.]
    sequence = prefix+block
    lengths = []
    for replacement in [[3., 2., 1., 0.], [2., 1., 0., -1.], [1., 0., -1., -2.]]:
        sequence[3:7] = replacement
        lengths.append(len(sequence))
    assert lengths == [7, 7, 7]
    assert sequence[:3] == prefix
    sequence += ['EOI', 'next-text']
    assert len(sequence) == 9 and sequence.count('EOI') == 1
    projection = torch.tensor([[1., 2.], [-1., 3.]])
    old = torch.tensor([[1., 0.], [0., 1.]]) @ projection
    new = torch.tensor([[2., 0.], [0., 1.]]) @ projection
    assert not torch.equal(old, new)
    return {'length_during_three_replacements': lengths, 'final_sequence': sequence,
            'wrong_append_length_after_initial_plus_three_updates': 3+4*4,
            'old_image_K': old.tolist(), 'new_image_K': new.tolist(),
            'boundary': 'synthetic replacement trace, not a denoising solver or official KV cache'}


def budget():
    positions = [(256//8//k)**2 for k in [1, 2, 4, 8]]
    assert positions == [1024, 256, 64, 16]
    lengths = [100+n+2 for n in [1024, 16]]
    assert lengths == [1126, 118]
    assert 2560//256 == 10 and 2560//16 == 160
    return {'image_positions': positions, 'image_only_reduction': 64,
            'length_with_100_text_and_markers': lengths, 'total_length_ratio': lengths[0]/lengths[1],
            'quadratic_term_ratio': (lengths[0]/lengths[1])**2,
            'images_at_fixed_2560_patch_budget': [10, 160], 'measured_latency': None}


def printed_metrics():
    parity = 1/.029
    fid_ratio = 29.6/16.8
    gains = [(29.4-25.4)/25.4, (35.2-33.7)/33.7]
    assert 34 < parity < 35 and 1.76 < fid_ratio < 1.77
    assert .157 < gains[0] < .158 and .044 < gains[1] < .045
    assert 51.9 < 52.0
    return {'inverse_fitted_FLOP_ratio': parity, 'same_budget_FID_ratio': fid_ratio,
            'CIDEr_relative_gains': gains, 'U_Net_accuracy_change_points': 51.9-52.,
            'boundary': 'paper-reported numbers and arithmetic, no new benchmark measurement'}


# Repair only the two failed float constructions; seven passing groups remain in v1.
for name, fn in [('epsilon_target', epsilon_target), ('supervision_routes', routing)]:
    record(name, fn)

paths = ['research/unified-transfusion-mechanism-spec-v1.md',
         'research/unified-transfusion-mechanism-inputs-v1.json',
         'research/check-unified-transfusion-mechanisms-v2.py',
         'research/unified-transfusion-mechanism-check-v1.json',
         '.references/multimodal-unified/transfusion-v1/paper.pdf']
identities = [{'path': p, 'bytes': (ROOT/p).stat().st_size,
               'sha256': hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
report = {'passed': all(r['passed'] for r in results), 'date': '2026-10-18',
          'finished_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
          'python': platform.python_version(), 'torch': torch.__version__, 'device': 'cpu',
          'scope': 'Two dtype repairs only; seven unchanged passed groups remain in v1. '+spec['report_scope'], 'groups': results, 'identities': identities,
          'weights_downloaded': 0, 'model_runs': 0, 'optimizer_calls': 0, 'dependency_installs': 0}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'passed': report['passed'], 'groups': [{k: v for k, v in r.items() if k != 'observed'}
                                                       for r in results]}, ensure_ascii=False, indent=2))
raise SystemExit(0 if report['passed'] else 1)
