"""Original CPU arithmetic, not upstream execution or a model benchmark."""
from pathlib import Path
import json
import math
import platform
import numpy as np


def state(scores, values):
    m = float(np.max(scores))
    ex = np.exp(scores - m)
    return m, float(ex.sum()), ex @ values


def merge(a, b):
    m = max(a[0], b[0])
    wa, wb = math.exp(a[0] - m), math.exp(b[0] - m)
    return m, wa * a[1] + wb * b[1], wa * a[2] + wb * b[2]


def main():
    scores = np.array([1001., 999., -1000., 1002., 997.])
    values = np.array([[1., 4.], [-2., 3.], [9., -8.], [2., -1.], [0., 7.]])
    whole = state(scores, values)
    errors = []
    for cut in range(1, len(scores)):
        combined = merge(state(scores[:cut], values[:cut]), state(scores[cut:], values[cut:]))
        error = float(np.max(np.abs(combined[2] / combined[1] - whole[2] / whole[1])))
        assert error < 1e-14
        errors.append(error)
    recursive = state(scores[:1], values[:1])
    for j in range(1, len(scores)):
        recursive = merge(recursive, state(scores[j:j+1], values[j:j+1]))
    recursive_error = float(np.max(np.abs(recursive[2]/recursive[1] - whole[2]/whole[1])))
    assert recursive_error < 1e-14
    zero_query = state(np.zeros(len(values)), values)
    mean = zero_query[2] / zero_query[1]
    assert np.array_equal(mean, values.mean(axis=0))
    assert not np.array_equal(mean, values.sum(axis=0))

    residual = np.tril(np.ones((4, 4)))
    rank = int(np.linalg.matrix_rank(residual))
    cross_ranks = [int(np.linalg.matrix_rank(residual[i:, :i])) for i in range(1, 4)]
    assert rank == 4 and cross_ranks == [1, 1, 1]
    # Row-normalizing this causal source matrix preserves its nonzero diagonal.
    average_matrix = residual / residual.sum(axis=1, keepdims=True)
    assert np.linalg.matrix_rank(average_matrix) == 4

    # Figure 7, rows H/Lb .7,.6,.5,.4,.3, columns d/Lb 15,30,45,60,75.
    baseline = np.array([[2.017,1.909,1.875,1.851,1.858],
                         [1.990,1.902,1.862,1.852,1.862],
                         [1.973,1.883,1.859,1.849,1.854],
                         [1.952,1.868,1.850,1.849,1.857],
                         [1.926,1.857,1.851,1.847,1.858]])
    attnres = np.array([[1.954,1.890,1.843,1.828,1.824],
                        [1.931,1.863,1.830,1.817,1.818],
                        [1.917,1.841,1.819,1.812,1.817],
                        [1.893,1.823,1.815,1.813,1.813],
                        [1.877,1.816,1.802,1.806,1.820]])
    improvements = baseline-attnres
    assert np.all(improvements > 0)
    assert np.unravel_index(baseline.argmin(), baseline.shape) == (4, 3)
    assert np.unravel_index(attnres.argmin(), attnres.shape) == (4, 2)
    assert abs(improvements.min()-.019) < 1e-14
    assert abs(improvements.max()-.063) < 1e-14
    compute = 5.6
    block_loss = 1.870 * compute ** (-.058)
    equal_baseline_compute = (block_loss / 1.891) ** (-1/.057)
    ratio = equal_baseline_compute / compute
    assert 1.24 < ratio < 1.26
    p, v = 4, 2
    c = p*v
    naive = c*(c-1)//2
    cached = p*(p-1)//2+(v-1)*p*p
    assert (naive, cached) == (28,22)
    result = {
        'scope': 'Original independent arithmetic only; no model, training, GPU or speed benchmark.',
        'python': platform.python_version(), 'numpy': np.__version__,
        'online_merge_max_errors_by_split': errors,
        'recursive_online_merge_error': recursive_error,
        'zero_query_output': mean.tolist(), 'residual_sum': values.sum(axis=0).tolist(),
        'ordinary_residual_rank': rank, 'strict_cross_cut_ranks': cross_ranks,
        'figure7_improvement_range': [float(improvements.min()), float(improvements.max())],
        'fit_C': compute, 'baseline_loss': 1.891*compute**(-.057),
        'block_loss': block_loss, 'equal_loss_baseline_compute': equal_baseline_compute,
        'equal_loss_compute_ratio': ratio,
        'pipeline_units': {'P':p, 'V':v, 'naive':naive, 'cached':cached, 'ratio':naive/cached},
        'checks_passed': True,
    }
    out = Path(__file__).with_suffix('.json')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
