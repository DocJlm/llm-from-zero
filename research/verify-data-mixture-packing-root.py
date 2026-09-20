"""Root NumPy forward and parameter finite differences, independent of Lab37."""
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/37-data-mixture-packing'
def load(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

freeze = ROOT/'research/reading/data-mixture-packing-delivery-sha256.json'
assert sha(freeze) == '88df00e14e447a4d1a8199847304254d449879f903d7238532d81f76df72a8d1'
for row in load(freeze)['files']:
    assert sha(ROOT/row['path']) == row['sha256'], row['path']
r = load(LAB/'outputs/cpu-float64-20260920/report.json')
corpus = load(LAB/'corpus.json')['documents']
chars = sorted(set(''.join(x['text'] for x in corpus)))
ids = {c:i+3 for i,c in enumerate(chars)}
by_id = {x['id']:[1]+[ids[c] for c in x['text']]+[2] for x in corpus}
selected = [by_id[x] for x in r['config']['packing_document_ids']]
V,D,T = 104,8,48
delta = .03*np.sin(np.arange(D*D).reshape(D,D))
params = [ .3*np.sin(np.arange(V*D).reshape(V,D)*.173),
           .2*np.cos(np.arange(T*D).reshape(T,D)*.119),
           .7*np.eye(D)+delta, .9*np.eye(D)-delta, np.eye(D)+delta,
           .25*np.cos(np.arange(D*V).reshape(D,V)*.071)]

def compute():
    e,p,wq,wk,wv,head = params
    outputs = []; losses = []
    for sequence in selected:
        x = e[sequence[:-1]]+p[:len(sequence)-1]
        q,k,v = x@wq,x@wk,x@wv
        rows = []
        for i in range(len(x)):
            scores = (k[:i+1]@q[i])/math.sqrt(D)
            weights = np.exp(scores-np.max(scores)); weights /= sum(weights)
            rows.append((x[i]+weights@v[:i+1])@head)
        z = np.array(rows)
        maxima = np.max(z,axis=1)
        loss = maxima+np.log(np.exp(z-maxima[:,None]).sum(axis=1))-z[np.arange(len(z)),sequence[1:]]
        outputs.append(z); losses.extend(loss)
    return outputs,float(np.mean(losses))

out,loss = compute()
error = max(float(np.max(np.abs(z-np.array(expected)[0]))) for z,expected in zip(out,r['packing']['independent_logits']))
assert error < 1e-12 and abs(loss-r['packing']['packed_mean_loss']) < 1e-12
flat_grad = np.array(r['packing']['packed_gradient'])
probes = []; offset = 0
for pi,array in enumerate(params):
    for ix in [0,array.size//2,array.size-1]:
        index = np.unravel_index(ix,array.shape); original = array[index]
        array[index] = original+1e-5; plus = compute()[1]
        array[index] = original-1e-5; minus = compute()[1]
        array[index] = original
        estimated = (plus-minus)/2e-5
        gap = abs(estimated-flat_grad[offset+ix])
        assert gap < 2e-9, (pi,index,gap)
        probes.append({'parameter':pi,'flat_index':ix,'gradient_error':float(gap)})
    offset += array.size
with tempfile.TemporaryDirectory(prefix='lab37-root-') as tmp:
    folder = Path(tmp)/'new'
    command = [sys.executable,'-X','utf8',str(LAB/'mixture_packing.py'),'--output',str(folder)]
    run = subprocess.run(command,cwd=tmp,capture_output=True,text=True,encoding='utf-8')
    assert run.returncode == 0, run.stderr
    assert load(folder/'report.json') == r
    saved = {p.name:sha(p) for p in folder.iterdir()}
    refused = subprocess.run(command,cwd=tmp,capture_output=True,text=True,encoding='utf-8')
    assert refused.returncode != 0 and saved == {p.name:sha(p) for p in folder.iterdir()}
record = {'frozen_files_verified':len(load(freeze)['files']),'independent_NumPy_logits_max_error':error,
          'independent_NumPy_mean_loss':loss,'parameter_finite_difference_probes':probes,
          'foreign_cwd_full_report_equal':True,'saved_files_unchanged_on_refusal':len(saved),
          'scope':'Original arrays only. NumPy independent per-document forward/CE, 18 parameter central differences; full gradient and event replay additionally covered by separately read/run author verifier. No training/GPU.'}
(ROOT/'research/data-mixture-packing-root-independent.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False,indent=2))
