"""Re-run the numerical comparisons against the saved results without the upstream PDF."""
from importlib import import_module
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
probe = import_module('adam-epsilon-20261230')
torch = probe.torch


def main():
    if not __debug__:
        raise ValueError('Enable assertions')
    saved = json.loads(probe.RESULT.read_bytes())
    if torch.__version__.split('+')[0] != '2.8.0':
        raise ValueError('The recorded CPU tests use PyTorch 2.8.0')
    assert probe.sha(probe.SELF.read_bytes()) == saved['driver']
    # Compare local CPU results to the saved values. Do not require author paths.
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    displayed = 0
    for beta in (.99, .999):
        measured, worst = probe.compare(beta)
        expected = [r for r in saved['rows'] if r['beta2'] == beta]
        assert len(expected) == len(measured) == 15 and worst < 1e-13
        for actual, ref in zip(measured, expected, strict=True):
            assert set(actual) == set(ref)
            for key in ('gradient','step','beta2'):
                assert actual[key] == ref[key]
            for key in ('q','pytorch','handout','adjusted','firstStepOnly'):
                assert math.isclose(actual[key], ref[key], rel_tol=1e-12, abs_tol=2e-14)
            if actual['gradient'] > 0:
                displayed += 3
    assert displayed == 54
    print('已逐步复算，页面的 54 种组合都与保存的数值相符。')
    linear = probe.linear_probe()
    assert linear['initial'] == saved['linearFloat32']['initial']
    for branch in ('pytorch','handout'):
        got = torch.tensor(linear[branch], dtype=torch.float64)
        baseline = torch.tensor(saved['linearFloat32'][branch], dtype=torch.float64)
        torch.testing.assert_close(got,baseline,atol=1e-4,rtol=0)
    print('线性层更新 1000 次，两种写法的权重最大绝对差为',linear['maxAbs']['1000'])
    print('与记录分别按绝对容差 0.0001 核对。没有运行课程方的评分器或重新核对讲义文件。')


if __name__ == '__main__':
    main()
