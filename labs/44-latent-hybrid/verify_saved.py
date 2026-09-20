"""Verify saved data with standard-library scalar algebra, never importing the Torch core."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import scalar_oracle as oracle

HERE = Path(__file__).resolve().parent
DEFAULT = HERE / 'runs/2026-09-20-cpu-v1/report.json'


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def close(a, b, message, tolerance=2e-10):
    error = oracle.nested_error(a, b)
    require(error < tolerance, f'{message}: {error}')
    return error


def verify(path):
    saved = json.loads(path.read_text(encoding='utf-8'))
    for name, expected in saved['sources'].items():
        require(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == expected, 'source changed: ' + name)
    require(hashlib.sha256((HERE / 'config.json').read_bytes()).hexdigest() == saved['config_sha256'], 'config changed')
    config = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
    require(saved['config'] == config, 'embedded config differs')
    data = saved['mla']
    x, w, d = data['inputs'], data['weights'], data['dimensions']
    out, p = oracle.mla(x, w, d)
    baseline = data['computations']['expanded']['gradients_full']
    output_error, analytic_error = 0., 0.
    for mode, computation in data['computations'].items():
        for key in ('output', 'chunks_output', 'token_output'):
            output_error = max(output_error, close(out, computation[key], 'MLA ' + mode + key))
        close(p, computation['probabilities'], 'MLA probabilities')
        for key in ('gradients_full', 'gradients_chunks'):
            gradient = computation[key]
            close(oracle.squared_objective(out), gradient['objective'], 'objective')
            analytic_error = max(analytic_error, close(baseline['input'], gradient['input'], 'input gradient'))
            require(set(gradient['parameters']) == set(w), 'parameter gradient keys')
            for name in w:
                analytic_error = max(analytic_error, close(baseline['parameters'][name], gradient['parameters'][name], name + ' gradient'))
    objective = lambda: oracle.squared_objective(oracle.mla(x, w, d)[0])
    numeric = []
    for name, container, indices, expected in [
        ('input[0,2,1]', x, [0, 2, 1], baseline['input'][0][2][1]),
        ('gain[1]', w['gain'], [1], baseline['parameters']['gain'][1]),
        ('down[1,2]', w['down'], [1, 2], baseline['parameters']['down'][1][2]),
        ('key_up[1,0,2]', w['key_up'], [1, 0, 2], baseline['parameters']['key_up'][1][0][2]),
        ('output[2,3]', w['output'], [2, 3], baseline['parameters']['output'][2][3])]:
        finite_difference = oracle.difference(objective, container, indices)
        error = close(finite_difference, expected, name + ' finite difference', 2e-8)
        numeric.append(dict(name=name, difference=finite_difference, analytic=expected, error=error))
    h, dk, dr, dv, r = (d[k] for k in ('heads', 'content', 'rotary', 'value', 'latent'))
    batch, length = len(x), len(x[0])
    bytes_expected = dict(expanded_repeated_position=batch * length * h * (dk + dr + dv) * 8,
                          expanded_shared_position=batch * length * (h * (dk + dv) + dr) * 8,
                          latent_shared_position=batch * length * (r + dr) * 8)
    require(data['budget']['bytes'] == bytes_expected, 'MLA bytes')
    require(data['actual_shared_cache']['storage_bytes'] == bytes_expected['latent_shared_position'], 'MLA storage')
    core = dict(expanded=2 * batch * h * length ** 2 * (dk + dr + dv),
                absorbed=2 * batch * h * length ** 2 * (2 * r + dr))
    require(data['budget']['full_square_core_flops'] == core, 'attention-core arithmetic')
    def count(value):
        return sum(count(v) for v in value) if isinstance(value, list) else 1
    require(data['parameter_count'] == sum(count(v) for v in w.values()) == 129, 'parameter count')
    counter = data['norm_counterexample']
    a = oracle.mv(counter['projection'], oracle.rms(counter['input'], [1., 1.], counter['epsilon']))
    b = oracle.rms(oracle.mv(counter['projection'], counter['input']), [1., 1.], counter['epsilon'])
    close(a, counter['projection_after_norm'], 'norm before projection')
    close(b, counter['norm_after_projection'], 'norm after projection')
    hybrid_error, gradient_error = 0., 0.
    pattern_count = 0
    for case in saved['hybrid'].values():
        docs, leak = case['documents'], case['leak_global']
        for pattern, row in case['patterns'].items():
            pattern_count += 1
            raw_x, weights = row['inputs'], row['weights']
            expected = oracle.hybrid(raw_x, weights, pattern, 3, docs, leak)
            graph = oracle.ancestors(pattern, length, 3, docs, leak)
            require(row['reachability'] == graph, 'reachability mismatch')
            for label, result in row['outputs'].items():
                hybrid_error = max(hybrid_error, close(expected, result['output'], 'hybrid ' + label))
                total = 0
                for i, kind in enumerate(pattern):
                    slots = 3 if label.startswith('compact') and kind == 'L' else length
                    cache = result['cache']['layers'][i]
                    require(cache['positions'] == list(range(length - slots, length)), 'cache positions')
                    expected_bytes = slots * (2 + 2) * 8  # B=1, Hkv=1, key/value widths=2.
                    require(cache['logical_bytes'] == cache['storage_bytes'] == expected_bytes, 'cache storage bytes')
                    total += expected_bytes
                require(result['cache']['logical_bytes'] == result['cache']['storage_bytes'] == total, 'total cache')
            gradients = row['input_gradient']
            for t in range(length):
                for j in range(length):
                    close(math.fsum(abs(v) for v in gradients[t][j]), row['gradient_l1'][t][j], 'gradient L1')
                    if j not in graph[-1][t]:
                        require(all(v == 0 for v in gradients[t][j]), 'forbidden dependency has gradient')
            # Numeric input derivatives for distant, self, and cross-document paths.
            for t, j, channel in [(6, 0, 0), (6, 6, 2), (3, 1, 0)]:
                function = lambda: math.fsum(oracle.hybrid(raw_x, weights, pattern, 3, docs, leak)[0][t])
                numerical = oracle.difference(function, raw_x, [0, j, channel])
                gradient_error = max(gradient_error, close(numerical, gradients[t][j][channel], 'hybrid numeric gradient', 2e-8))
    sink = saved['sink']
    sink_p = oracle.softmax(sink['logits'] + [sink['sink']])
    sink_out = math.fsum(p * v[0] for p, v in zip(sink_p[:-1], sink['values'], strict=True))
    close(sink_p, sink['probabilities'], 'sink probabilities')
    close([sink_out], sink['output'], 'sink output')
    close(-sink_p[-1] * sink_out, sink['sink_gradient'], 'sink derivative')
    close(sink_out, 5 / 3, 'sink hand result')
    close(sink['no_sink_output'], [10 / 3], 'without sink')
    probe = saved['early_eviction']
    for name, row in probe['probes'].items():
        w0 = saved['hybrid']['single']['patterns']['LL']['weights'][0]
        sequence = row['inputs'][0]
        keys = [oracle.rotate(oracle.mv(w0['key'], value), t) for t, value in enumerate(sequence)]
        values = [oracle.mv(w0['value'], value) for value in sequence]
        results = {}
        for correct in (True, False):
            outputs = []
            for t in (3, 4):
                visible = [1, 2, 3] if t == 3 and correct else ([2, 3] if t == 3 else [2, 3, 4])
                q = oracle.rotate(oracle.mv(w0['query'], sequence[t]), t)
                probs = oracle.softmax([oracle.dot(q, keys[j]) / math.sqrt(2) for j in visible])
                mixed = [math.fsum(p * values[j][k] for p, j in zip(probs, visible, strict=True)) for k in range(2)]
                delta = oracle.mv(w0['output'], mixed)
                outputs.append([x + y for x, y in zip(sequence[t], delta, strict=True)])
            results[correct] = [outputs]
        close(results[True], row['correct'], 'early-eviction correct')
        close(results[False], row['wrong'], 'early-eviction wrong')
        close(oracle.nested_error(results[True], results[False]), row['maximum_error'], 'early-eviction error')
    require(probe['probes']['original']['maximum_error'] == 0, 'preserve coincident original outputs')
    require(probe['probes']['one_value_changed']['maximum_error'] > 1e-5, 'controlled fault not observed')
    expected_sources = list(range(20)) + [18, 18, 18, 18, 19]
    require(saved['depth_sharing']['sources'] == expected_sources, 'depth source mapping')
    return dict(status='passed', report=str(path.resolve()), report_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                source_hashes_checked=len(saved['sources']), mla_scalar_output_error=output_error,
                mla_all_saved_analytic_gradient_error=analytic_error, mla_numeric_gradients=numeric,
                hybrid_cases=pattern_count, hybrid_scalar_output_error=hybrid_error,
                hybrid_numeric_gradient_error=gradient_error,
                scope='CPU scalar forward, selected independent finite differences, all stored analytic cross-path gradients, graph reachability, cache arithmetic and sink. No training/quality/GPU validation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', nargs='?', type=Path, default=DEFAULT)
    args = parser.parse_args()
    print(json.dumps(verify(args.report), ensure_ascii=False, indent=2, allow_nan=False))
