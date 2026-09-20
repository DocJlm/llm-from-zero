"""Bounded independent cases for frozen Lab49. Does not rerun its full suite."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/49-moe-mtp'
OUTPUT = ROOT/'research/reading/moe-mtp-independent-results-v1.json'
if OUTPUT.exists():
    raise FileExistsError(OUTPUT)
sys.path.insert(0, str(LAB))
import torch
import common
import moe
import mtp
import scalar_oracle as oracle

common.setup()
manifest = json.loads((ROOT/'research/reading/moe-mtp-lab-freeze.json').read_text(encoding='utf8'))
def check_frozen():
    result = []
    for item in manifest['files']:
        raw = (ROOT/item['path']).read_bytes()
        observed = hashlib.sha256(raw).hexdigest()
        assert len(raw) == item['bytes'] and observed == item['sha256'], item['path']
        result.append({'path': item['path'], 'bytes': len(raw), 'sha256': observed, 'matches': True})
    assert len(result) == 19
    return result

frozen_before = check_frozen()
generator = torch.Generator().manual_seed(14907)
def random(shape, scale=.3):
    return (torch.randn(shape, dtype=torch.float64, generator=generator)*scale).requires_grad_()

def directional(p, evaluate, exact, step=1e-5):
    direction = {key: torch.randn(value.shape, dtype=torch.float64, generator=generator)*.07
                 for key,value in p.items()}
    plus = common.plain({key: value.detach()+step*direction[key] for key,value in p.items()})
    minus = common.plain({key: value.detach()-step*direction[key] for key,value in p.items()})
    finite = (evaluate(plus)-evaluate(minus))/(2*step)
    analytic = sum(float((exact[key]*direction[key]).sum()) for key in p)
    assert abs(finite-analytic) < 2e-8, (finite, analytic)
    return {'step': step, 'analytic': analytic, 'stdlib_finite_difference': finite,
            'absolute_error': abs(finite-analytic), 'coordinates_touched': sum(v.numel() for v in p.values())}

# New sizes, new values, and all parameter/input coordinates perturbed simultaneously.
base = {'x': random((7,3), .8), 'router': random((3,5)),
        'w1': random((5,3,2)), 'w2': random((5,2,3))}
moe_cases = []
for kwargs in [dict(k=2, normalize=False), dict(k=2, normalize=True), dict(k=1, capacity=1)]:
    p = common.clone_parameters(base)
    y, route = moe.forward(p, **kwargs)
    scalar = oracle.moe_forward(common.plain(p), **kwargs)
    forward_error = oracle.max_error(common.plain(y), scalar)
    assert forward_error < 1e-12
    exact = common.gradients(moe.primary_loss(y), p)
    region = oracle.moe_region_signature(common.plain(p), kwargs['k'])
    def evaluate(q):
        assert oracle.moe_region_signature(q, kwargs['k']) == region
        return oracle.moe_loss(q, **kwargs)
    moe_cases.append({'conditions': kwargs, 'forward_error': forward_error,
                      'directions': directional(p, evaluate, exact),
                      'load_before': route['load_before_capacity'].tolist(),
                      'load_after': route['load_after_capacity'].tolist()})

# A capacity-limited route is order dependent, even after restoring original row order.
p = moe.make_parameters(common.load_config())
original, orig_route = moe.forward(p, capacity=2)
order = torch.tensor([2,1,0,3,4,5])
permuted = dict(p)
permuted['x'] = p['x'][order]
changed, changed_route = moe.forward(permuted, capacity=2)
restored = changed[torch.argsort(order)]
changed_rows = (original-restored).abs().amax(1).gt(1e-12).nonzero().flatten().tolist()
assert changed_rows == [0,2]
assert orig_route['dropped_rows'].tolist() == [2]
assert order[changed_route['dropped_rows']].tolist() == [0]
capacity_order = {'permutation': order.tolist(), 'different_original_rows': changed_rows,
                  'original_drop': [2], 'permuted_drop_in_original_coordinates': [0]}

# Padding before/inside documents, a one-token document, and an ID reused across rows.
config = copy.deepcopy(common.load_config())
config['seed'] = 14907
token_rows = [[0,1,3,2,0,1,0], [1,2,0,1,4,5,2], [1,0,0,0,0,0,0]]
doc_rows = [[-1,5,5,5,-1,8,-1], [5,5,-1,9,9,9,9], [11,-1,-1,-1,-1,-1,-1]]
tokens = torch.tensor(token_rows, dtype=torch.long)
documents = torch.tensor(doc_rows, dtype=torch.long)
labels, mask = mtp.label_table(tokens, documents, 3)
expected_labels = [[[ -100 for _ in range(3)] for _ in row] for row in token_rows]
expected_counts = [0,0,0]
for b,row in enumerate(doc_rows):
    for t,doc in enumerate(row):
        for offset in range(1,4):
            target = t+offset
            if target < len(row) and doc >= 0 and all(v == doc for v in row[t:target+1]):
                expected_labels[b][t][offset-1] = token_rows[b][target]
                expected_counts[offset-1] += 1
assert expected_counts == [6,3,1]
assert labels.tolist() == expected_labels
mtp_cases = []
for mode in ['parallel','sequential']:
    p = mtp.make_parameters(config, mode)
    z = mtp.forward(p, tokens, documents, config, mode)
    sums, counts, _, _ = mtp.loss_components(z, tokens, documents)
    loss, _ = mtp.combine_loss(sums, counts, config['mtp']['lambda'])
    exact = common.gradients(loss, p)
    scalar = oracle.mtp_forward(common.plain(p), token_rows, doc_rows, config, mode)
    error = oracle.max_error(common.plain(z), scalar)
    assert error < 1e-12 and counts == expected_counts
    probe = directional(p, lambda q: oracle.mtp_loss(q, token_rows, doc_rows, config, mode), exact)
    embedded = p['embedding'][tokens].detach()
    baseline = mtp.forward(p, tokens, documents, config, mode, embedded=embedded).detach()
    modified = embedded.clone()
    # In row1's second document: anchor3, change only teacher token at t+2=5.
    modified[1,5] += torch.tensor([.31,-.19,.23,-.11], dtype=torch.float64)
    after = mtp.forward(p, tokens, documents, config, mode, embedded=modified).detach()
    impact = (baseline[1,3]-after[1,3]).abs().amax(-1)
    assert impact[0] == 0 and impact[1] == 0
    assert impact[2] == 0 if mode == 'parallel' else impact[2] > 1e-5
    assert torch.equal(baseline[0], after[0])
    assert torch.equal(baseline[1,:2], after[1,:2])
    # Same document ID5 exists in another batch row; position gradients must not mix rows.
    cross = embedded.clone()
    cross[0,2] += torch.tensor([.17,.29,-.13,-.07], dtype=torch.float64)
    cross_output = mtp.forward(p, tokens, documents, config, mode, embedded=cross).detach()
    assert torch.equal(baseline[1], cross_output[1])
    # Fully unlabeled third row must add no parameter gradient, while global counts remain valid.
    short = mtp.forward(p, tokens[2:3], documents[2:3], config, mode)
    empty_sums, empty_counts, _, _ = mtp.loss_components(short, tokens[2:3], documents[2:3])
    empty_loss, _ = mtp.combine_loss(empty_sums, empty_counts, .2, global_counts=counts)
    empty_grad = common.gradients(empty_loss, p)
    assert empty_counts == [0,0,0] and max(float(v.abs().max()) for v in empty_grad.values()) == 0
    mtp_cases.append({'mode': mode, 'counts': counts, 'stdlib_forward_error': error,
                      'directional_check': probe, 't_plus_2_impact_at_anchor_by_head': impact.tolist(),
                      'same_ID_cross_batch_isolated': True,
                      'unlabeled_microbatch_with_global_counts_gradient_zero': True})

frozen_after = check_frozen()
assert frozen_before == frozen_after
result = {'scope': 'Independent new shape/value/direction/packing/capacity-order cases; not a replay of the32 authored checks or complete Jacobian suite. Existing stdlib oracle was read and reused, not claimed as a new reviewer-written oracle.',
          'frozen_19_before_and_after': frozen_after,
          'seed_for_new_cases': 14907, 'environment': {'python': sys.version, 'torch': torch.__version__},
          'moe_new_cases': moe_cases, 'capacity_order_counterexample': capacity_order,
          'mtp_layout': {'tokens': token_rows, 'documents': doc_rows, 'counts': expected_counts},
          'mtp_new_cases': mtp_cases,
          'not_done': ['model training or optimizer update','GPU resource measurement','complete32-check replay','full original papers reread','gated upstream code','site build/browser/deployment']}
with OUTPUT.open('x', encoding='utf8') as handle:
    json.dump(result, handle, ensure_ascii=False, indent=2)
    handle.write('\n')
print(json.dumps({'frozen_files': 19, 'moe_cases': moe_cases, 'capacity_order': capacity_order,
                  'mtp_cases': mtp_cases, 'output': str(OUTPUT.relative_to(ROOT))}, ensure_ascii=False, indent=2))
