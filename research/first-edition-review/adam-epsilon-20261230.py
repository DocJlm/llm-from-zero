"""Small independent CPU probes for lesson 409. No imports from course solutions or network."""
import argparse
import hashlib
import inspect
import json
import math
from pathlib import Path
import sys

import torch
from torch.optim import AdamW
from torch.optim import adam

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
RESULT = SELF.with_suffix('.json')
PDF = ROOT / '.references/byte-accounting/cs336/cs336_assignment1_basics.pdf'
OFFICIAL = {
    'handout': 'fd613bc4c2932a8beb7a274c6bfc698420c71ae3',
    'adam.py': '2b350962f6865036d107f6d37630e3ac9caf61ea',
    'adamw.py': 'b61a3f61b668acf67b28e916eef811e04f30a516'
}
STEPS = (1, 10, 1000)
GRADIENTS = (1e-8, 1e-6, 2., 0., -1e-8)
EPS = 1e-8
RATE = .1


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identify(name, data):
    oid = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    assert oid == OFFICIAL[name]
    return dict(blob=oid, sha256=sha(data), bytes=len(data))


def inputs():
    result = dict(handout=identify('handout', PDF.read_bytes()))
    for component in (adam._single_tensor_adam, AdamW):
        path = Path(inspect.getfile(component))
        data = path.read_bytes().replace(b'\r\n', b'\n')
        result[path.name] = identify(path.name, data)
    assert set(result) == OFFICIAL.keys()
    return result


def compare(beta2):
    # Do not use the closed-form answer in either update loop.
    g = torch.tensor(GRADIENTS, dtype=torch.float64)
    w = torch.nn.Parameter(torch.zeros_like(g))
    opt = AdamW([w], lr=RATE, betas=(.9, beta2), weight_decay=0., eps=EPS,
                foreach=False, fused=False)
    first, second = torch.zeros_like(g), torch.zeros_like(g)
    rows = []
    worst = 0.
    for t in range(1, 1001):
        old = w.detach().clone()
        w.grad = g.clone()
        opt.step()
        delta = old - w.detach()
        first = .9*first + (1-.9)*g
        second = beta2*second + (1-beta2)*g.square()
        q = math.sqrt(1-beta2**t)
        adjusted = RATE*q/(1-.9**t)
        original = adjusted*first/(second.sqrt()+EPS)
        mapped = adjusted*first/(second.sqrt()+EPS*q)
        stale = adjusted*first/(second.sqrt()+EPS*math.sqrt(1-beta2))
        actual = opt.state[w]
        assert int(actual['step']) == t
        for name, expected in [('exp_avg', first), ('exp_avg_sq', second)]:
            torch.testing.assert_close(actual[name], expected, atol=0., rtol=3e-13)
        torch.testing.assert_close(delta, mapped, atol=2e-14, rtol=1e-12)
        worst = max(worst, (delta-mapped).abs().max().item())
        if t not in STEPS:
            continue
        for j, value in enumerate(GRADIENTS):
            base = RATE*value/(abs(value)+EPS)
            alternative = RATE*value/(abs(value)+EPS/q)
            assert math.isclose(base, delta[j].item(), abs_tol=2e-14)
            assert math.isclose(alternative, original[j].item(), abs_tol=2e-14)
            rows.append(dict(beta2=beta2, step=t, gradient=value, q=q,
                             pytorch=delta[j].item(), handout=original[j].item(),
                             adjusted=mapped[j].item(), firstStepOnly=stale[j].item()))
        if t == 1:
            assert torch.equal(stale, mapped)
            assert not torch.allclose(delta, original, atol=1e-4)
        else:
            assert abs((stale-delta)[0].item()) > .01
    return rows, worst


def linear_probe():
    # Recreate the public test's inputs. Use our own update with the equation
    # on p.32. The private reference weights and the test suite are not used.
    torch.manual_seed(42)
    a = torch.nn.Linear(3, 2, bias=False)
    b = torch.nn.Parameter(a.weight.detach().clone())
    opt = AdamW(a.parameters(), lr=.001, betas=(.9, .999), eps=EPS, weight_decay=.01,
                foreach=False, fused=False)
    m, v = torch.zeros_like(b), torch.zeros_like(b)
    before = sha(str(a.weight.detach().tolist()).encode())
    differences = {}
    for t in range(1, 1001):
        x = torch.rand(3)
        y = torch.stack([x[0]+x[1], -x[2]])
        opt.zero_grad(set_to_none=True)
        b.grad = None
        (a(x)-y).square().sum().backward()
        (torch.nn.functional.linear(x, b)-y).square().sum().backward()
        if t == 1:
            assert torch.equal(a.weight.grad, b.grad)
        opt.step()
        with torch.no_grad():
            m.lerp_(b.grad, 1-.9)
            v.mul_(.999).addcmul_(b.grad, b.grad, value=1-.999)
            b.mul_(1-.001*.01)
            rate = .001*math.sqrt(1-.999**t)/(1-.9**t)
            b.addcdiv_(m, v.sqrt()+EPS, value=-rate)
            if t in STEPS:
                differences[str(t)] = (a.weight-b).abs().max().item()
    assert a.weight.dtype == torch.float32 and a.weight.device.type == 'cpu'
    return dict(maxAbs=differences, closeWithAtol1eMinus4=torch.allclose(a.weight,b,atol=1e-4),
                exact=torch.equal(a.weight,b), initial=before, pytorch=a.weight.detach().tolist(),
                handout=b.detach().tolist())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if not __debug__ or torch.__version__ != '2.8.0+cpu':
        raise RuntimeError('Use CPU torch 2.8.0 with assertions enabled')
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    source = inputs()
    trials = [compare(b) for b in (.99,.999)]
    report = dict(driver=sha(SELF.read_bytes()), torch=torch.__version__, python=sys.version.split()[0],
                  commit=torch.version.git_version, sources=source, handoutRevision='a158843b20107949f1a8d7df1b05cd33b9166712',
                  inspectedTest='7aaaf1ffe94e4dfd303f87666c2695cf387a1069', probe='constant prescribed gradients, float64, no weight decay',
                  rows=trials[0][0]+trials[1][0], maxAbsMapped=max(v for _,v in trials),
                  linearFloat32=linear_probe())
    if args.record:
        with RESULT.open('x', encoding='utf8', newline='\n') as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2, allow_nan=False)
            fp.write('\n')
    else:
        assert report == json.loads(RESULT.read_bytes())
    linear = report['linearFloat32']
    print('rows', len(report['rows']), 'worst mapped', report['maxAbsMapped'])
    print('float32', linear['maxAbs'], linear['closeWithAtol1eMinus4'], linear['exact'])


if __name__ == '__main__':
    main()
