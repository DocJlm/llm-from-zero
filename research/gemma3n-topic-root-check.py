"""Root review: independent NumPy computation and numerical derivatives, CPU only."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/38-gemma3n'
sys.path.insert(0, str(LAB))
from mechanisms import gemma_altup, ple_prepare, ple_inject


def norm(a):
    return a / np.sqrt(np.mean(a * a, axis=-1, keepdims=True) + 1e-6)


def altup(arrays):
    x, r, p, c = arrays
    k, n, d = x.shape
    predicted = np.empty_like(x)
    for t in range(n):
        feature = np.tanh(r @ (norm(x[0, t]) / d))
        for i in range(k):
            predicted[i, t] = x[i, t]
            for j in range(k):
                predicted[i, t] += np.dot(p[i*k+j], feature) * x[j, t]
    activated = predicted[0] + np.tanh(predicted[0])
    corrected = predicted.copy()
    for t in range(n):
        feature = np.tanh(r @ (norm(activated[t]) / d))
        for i in range(k):
            corrected[i, t] += (1 + np.dot(c[i], feature)) * (activated[t]-predicted[0, t])
    return corrected


def ple(arrays):
    table, initial, proj, states, gate, output, scale = arrays
    ids = [1, 2]
    prepared = np.empty((2, 2, 2))
    for n in range(2):
        for layer in range(2):
            raw = np.array([np.dot(row, initial[n]) for row in proj[layer]]) / np.sqrt(3)
            prepared[n, layer] = (table[ids[n], layer]*np.sqrt(2) + norm(raw))/np.sqrt(2)
    answer = states.copy()
    for n in range(2):
        u = gate @ (states[0, n] * scale)
        gelu = .5*u*(1+np.tanh(np.sqrt(2/np.pi)*(u+.044715*u**3)))
        delta = norm(output @ (gelu * prepared[n, 0]))
        for route in range(1, len(states)):
            answer[route, n] += delta
    return answer


def compare(seed, name, shapes, oracle, production):
    rng = np.random.default_rng(seed)
    arrays = [rng.normal(0, .3, shape) for shape in shapes]
    tensors = [torch.tensor(a, dtype=torch.float64, requires_grad=True) for a in arrays]
    expected = oracle(arrays)
    actual = production(tensors)
    forward = float(np.max(np.abs(actual.detach().numpy()-expected)))
    weights = rng.normal(size=expected.shape)
    (actual * torch.tensor(weights)).sum().backward()
    max_gradient = 0.
    probes = 0
    for a, t in zip(arrays, tensors):
        for flat in np.unique([0, a.size//2, a.size-1]):
            index = np.unravel_index(flat, a.shape)
            value = a[index]
            a[index] = value+1e-6
            plus = np.sum(oracle(arrays)*weights)
            a[index] = value-1e-6
            minus = np.sum(oracle(arrays)*weights)
            a[index] = value
            numerical = (plus-minus)/2e-6
            max_gradient = max(max_gradient, abs(numerical-t.grad[index].item()))
            probes += 1
    assert forward < 1e-12, (name, forward)
    assert max_gradient < 2e-7, (name, max_gradient)
    return dict(name=name, seed=seed, forward_max_error=forward, gradient_max_error=max_gradient, probes=probes)


def main():
    torch.set_num_threads(1)
    records = []
    for seed in [11, 29, 47]:
        records.append(compare(seed, 'AltUp K3 N2 D4', [(3,2,4),(3,4),(9,3),(3,3)], altup,
            lambda ts: gemma_altup(*ts, expensive=lambda z: z+z.tanh())[0]))
        records.append(compare(seed, 'PLE prepare and injection', [(4,2,2),(2,3),(2,2,3),(3,2,3),(2,3),(3,2),(3,)], ple,
            lambda ts: ple_inject(ts[3],ple_prepare(torch.tensor([1,2]),ts[0],ts[1],ts[2])[:,0],*ts[4:])[0]))
    run = subprocess.run([sys.executable,'-X','utf8',str(LAB/'checks.py')], cwd=ROOT.parent,
                         capture_output=True,text=True,encoding='utf-8')
    assert run.returncode == 0, run.stdout+run.stderr
    destination = ROOT/'research/reading/gemma3n-topic-root-foreign.json'
    cli = subprocess.run([sys.executable,'-X','utf8',str(LAB/'run_lab.py'),'--output',str(destination)],
                         cwd=ROOT.parent,capture_output=True,text=True,encoding='utf-8')
    assert cli.returncode == 0, cli.stdout+cli.stderr
    saved = LAB/'results/reference.json'
    before = hashlib.sha256(saved.read_bytes()).hexdigest()
    refused = subprocess.run([sys.executable,'-X','utf8',str(LAB/'run_lab.py'),'--output',str(saved)],
                             cwd=ROOT.parent,capture_output=True,text=True,encoding='utf-8')
    assert refused.returncode != 0 and hashlib.sha256(saved.read_bytes()).hexdigest() == before
    assert json.loads(destination.read_text(encoding='utf-8')) == json.loads(saved.read_text(encoding='utf-8'))
    evidence = dict(scope='Original CPU mechanisms only; no Gemma weights, model training or speed measurement.',
        independent_cases=records, author_tests=run.stdout+run.stderr, foreign_cwd_identical=True,
        refused_overwrite=True, source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in LAB.glob('*.py')})
    with (ROOT/'research/reading/gemma3n-topic-root-check.json').open('x',encoding='utf-8') as f:
        json.dump(evidence,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(records,indent=2))


if __name__ == '__main__':
    main()
