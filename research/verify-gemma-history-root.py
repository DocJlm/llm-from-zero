"""Root review: independent NumPy/central differences and actual foreign-cwd runs."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/36-gemma-history'
sys.path.insert(0, str(LAB))
from gemma_arithmetic import gqa


def oracle(q, k, v, *, window, cap, norm, factor, base, scale):
    # Per-pair scalar rotations and per-query visible-key enumeration.
    def rotate(x, t):
        a = list(x)
        if norm:
            den = math.sqrt(sum(z*z for z in a) / len(a) + 1e-6)
            a = [z / den for z in a]
        d = len(a) // 2
        out = [0.] * (2*d)
        for r in range(d):
            angle = t * base ** (-r/d) / factor
            out[r] = a[r]*math.cos(angle) - a[r+d]*math.sin(angle)
            out[r+d] = a[r]*math.sin(angle) + a[r+d]*math.cos(angle)
        return out
    hq, tmax, width = q.shape
    result = np.zeros_like(q)
    for h in range(hq):
        kh = h // (hq // len(k))
        for t in range(tmax):
            keys = list(range(max(0, t-window+1) if window else 0, t+1))
            qr = rotate(q[h,t], t)
            scores = []
            for j in keys:
                kr = rotate(k[kh,j], j)
                s = sum(a*b for a,b in zip(qr,kr)) / math.sqrt(scale)
                scores.append(s if cap is None else cap*math.tanh(s/cap))
            w = [math.exp(s-max(scores)) for s in scores]
            for c in range(width):
                result[h,t,c] = sum(a*v[kh,j,c] for a,j in zip(w,keys))/sum(w)
    return result


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    torch.set_num_threads(1)
    freeze_path = ROOT/'research/reading/gemma-history-topic-freeze.json'
    assert sha(freeze_path) == 'b119f9df321288d18b614d6dd7d93b73038c0b6cc7ad435187eee944a985e06a'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    for row in freeze['files']:
        assert sha(ROOT/row['path']) == row['sha256'], row['path']
    rng = np.random.default_rng(36)
    cases = []
    for hq,hkv,t,d,window,cap,norm,factor in [
        (6,2,3,6,None,1.7,False,1.),
        (2,1,4,2,2,None,True,3.),
        (3,3,2,4,1,2.,True,1.5),
    ]:
        arrays = [rng.normal(0,.7,shape) for shape in [(hq,t,d),(hkv,t,d),(hkv,t,d)]]
        opts = dict(window=window,cap=cap,norm=norm,factor=factor,base=37.,scale=7.)
        tensors = [torch.tensor(a,dtype=torch.float64,requires_grad=True) for a in arrays]
        y = gqa(*tensors,window=window,cap=cap,qk_norm=norm,factor=factor,base=37.,query_scale=7.)[0]
        expected = oracle(*arrays,**opts)
        output_error = float(np.max(np.abs(y.detach().numpy()-expected)))
        weights = rng.normal(size=expected.shape)
        grads = torch.autograd.grad((y*torch.tensor(weights)).sum(),tensors)
        errors = []
        for a, g in zip(arrays,grads):
            numeric = np.zeros_like(a)
            for idx in np.ndindex(a.shape):
                old = a[idx]
                a[idx] = old + 1e-5
                plus = np.sum(oracle(*arrays,**opts)*weights)
                a[idx] = old - 1e-5
                minus = np.sum(oracle(*arrays,**opts)*weights)
                a[idx] = old
                numeric[idx] = (plus-minus)/2e-5
            errors.append(float(np.max(np.abs(g.numpy()-numeric))))
        assert output_error < 2e-12 and max(errors) < 2e-8, (output_error,errors)
        cases.append({'Q_KV_T_D':[hq,hkv,t,d],**opts,'output_error':output_error,'Q_K_V_gradient_errors':errors})
    with tempfile.TemporaryDirectory(prefix='gemma36-root-') as tmp:
        cwd = Path(tmp)
        def call(*args):
            return subprocess.run([sys.executable,'-X','utf8',*map(str,args)],cwd=cwd,capture_output=True,text=True,encoding='utf-8')
        checks = call(LAB/'check_examples.py')
        assert checks.returncode == 0, checks.stderr
        run = call(LAB/'run_lab.py')
        assert run.returncode == 0, run.stderr
        reference = json.loads((LAB/'results/reference-cpu/results.json').read_text(encoding='utf-8'))
        assert json.loads(run.stdout) == reference
        saved = cwd/'saved'
        first = call(LAB/'run_lab.py','--out',saved)
        assert first.returncode == 0, first.stderr
        before = sha(saved/'results.json')
        refused = call(LAB/'run_lab.py','--out',saved)
        assert refused.returncode != 0 and before == sha(saved/'results.json')
        report = {'scope':'Independent root NumPy scalar forward and all-coordinate central differences for Q/K/V; actual CPU tests; no model weights/GPU/full training.',
                  'frozen_files_verified':len(freeze['files']),'cases':cases,
                  'foreign_cwd_checks':checks.stdout+checks.stderr,'foreign_cwd_json_equals_reference':True,
                  'save_then_refuse_overwrite':True,'refusal':refused.stderr}
    destination = ROOT/'research/gemma-history-root-validation.json'
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='foreign_cwd_checks'},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
