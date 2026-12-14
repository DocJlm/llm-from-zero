"""Two CPU processes on one machine, no model download or timing claim."""
from datetime import timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from systems_mixed_batch import MixedBatch
import systems_detached_media as cache
import systems_media_evidence as sme

REPO = 'datawhalechina/llm-deploy'
PRIOR = '8135e5cebe7429fffe50d298313685eb5c3d34a81d8c8bbd9a7d340d96a37b80'
LAB = sme.D.parents[1]/'labs'/'74-tensor-context-parallel'
CFG = LAB/'config.json'
REPORT = LAB/'results/reference-v1/report.json'


def worker(rank, root):
    import torch
    import torch.distributed as dist
    from torch.nn.functional import gelu
    torch.set_num_threads(1)
    fixture = sme.read(CFG)['fixture']['mlp']
    saved = sme.read(REPORT)
    assert saved['complete'] and saved['fixture']['mlp']==fixture
    dense, = [p for p in saved['paths'] if p['id']=='mlp_dense']
    assert dense['complete']
    def tensor(value):
        return torch.tensor(value,dtype=torch.float64,device='cpu')
    x,A,a,B,c,u = (tensor(fixture[k]) for k in ['X','A','a','B','c','upstream_numerator'])
    group = fixture['feature_indices'][str(rank)]
    target = tensor(dense['forward']['Z'])
    def check(y,z):
        torch.testing.assert_close(y,z,atol=1e-12,rtol=1e-10)
        return y.numel()
    store = dist.FileStore(str(root/'join'),2)
    store.set_timeout(timedelta(seconds=35))
    stages = []
    def exchange(tag, value):
        stages.append(tag)
        store.set(f'{tag}/{rank}',json.dumps(value.detach().tolist(),allow_nan=False))
        peer = tensor(json.loads(store.get(f'{tag}/{1-rank}')))
        assert peer.shape==value.shape
        return [value,peer] if rank==0 else [peer,value]
    def add(tag, value):
        first,second = exchange(tag,value)
        return first+second
    try:
        # Column then row. Each partial result spans the same output coordinates.
        local = [t.detach().clone().requires_grad_() for t in (x,A[:,group],a[group],B[group,:])]
        product = gelu(local[0]@local[1]+local[2])@local[3]
        reduced = add('forward',product.detach())
        z = reduced+c
        assert check(z,target)==8
        assert not torch.allclose(reduced+2*c,target)
        # Explicit upstream gradient for each summand. No autograd across collectives.
        grad = u/fixture['n']
        product.backward(grad)
        dx = add('backward',local[0].grad)
        gx,gA,ga,gB,gc = (tensor(dense['backward']['gradients'][k]) for k in ['X','A','a','B','c'])
        checks = dict(X=check(dx,gx),A=check(local[1].grad,gA[:,group]),a=check(local[2].grad,ga[group]),
                      B=check(local[3].grad,gB[group,:]),c=check(grad.sum(0),gc))
        # Row then column. Complete preactivation before applying the nonlinearity.
        left = x[:,rank:rank+1]@A[rank:rank+1]
        joined = add('nonlinear-input',left)
        col = gelu(joined+a)@B[:,rank:rank+1]+c[rank:rank+1]
        cols = exchange('columns',col)
        assert check(torch.cat(cols,dim=1),target)==8
        wrong = add('wrong-width',col)
        assert wrong.shape==(4,1)
        bad = add('early-gelu',gelu(left+a/2))
        early = (bad@B+c-target).abs().max().item()
        assert early>.01
        # Data-parallel loss normalisation with different valid counts on each rank.
        part = [1,2,3] if rank==0 else [10]
        sums = tensor([sum(part),len(part),sum(part)/len(part)])
        sums = add('counts',sums)
        assert sums.tolist()==[16,4,12]
        report = dict(rank=rank,backend='FileStore',exchanges=stages,torch=str(torch.__version__),local_features=group,
                      output_checks=16,gradient_counts=checks,
                      partial_activation_error=round(early,10),wrong_width=list(wrong.shape),
                      valid_mean=float(sums[0]/sums[1]),mean_of_means=float(sums[2]/2))
        (root/f'rank-{rank}.json').write_text(json.dumps(report),encoding='utf8')
    finally:
        del store


def two_cpu():
    with tempfile.TemporaryDirectory(dir=cache.cache_root()) as d:
        root = Path(d)
        process = subprocess.Popen([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'--child',d])
        try:
            worker(0,root)
            status = process.wait(timeout=50)
            assert status==0
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)
        reports = [sme.read(root/f'rank-{r}.json') for r in [0,1]]
        assert [r['rank'] for r in reports]==[0,1]
        assert all(r['backend']=='FileStore' and len(r['exchanges'])==7 for r in reports)
        return dict(processes=reports,lab_config=sme.digest(CFG.read_bytes()),lab_report=sme.digest(REPORT.read_bytes()))

def animation(i,raw):
    from io import BytesIO
    from PIL import Image
    assert i==1215
    with Image.open(BytesIO(raw)) as im:
        assert im.format=='GIF' and im.n_frames==6
        for j in range(im.n_frames):
            im.seek(j)
            im.load()
            assert im.info['duration']==3000
    snapshots = []
    ids = [7,1,3]
    for n in [0,6,7,8,9,10]:
        table = [[p,min(n-4*k,4)] for k,p in enumerate(ids) if 4*k<n]
        assert sum(filled for p,filled in table)==n
        snapshots.append(table)
    assert snapshots==[[],[[7,4],[1,2]],[[7,4],[1,3]],[[7,4],[1,4]],
                       [[7,4],[1,4],[3,1]],[[7,4],[1,4],[3,2]]]
    return dict(frames=6,format='GIF',duration_ms=18000,snapshots=snapshots)


def charts():
    events = [[m+s for m in range(4)] for s in range(4)]
    busy = [sum(t in row for row in events) for t in range(7)]
    assert busy==[1,2,3,4,3,2,1]
    assert sum(busy)==16
    end = [6,8,5,7]
    free = [8-e for e in end]
    assert sum(free)==6
    rows = []
    for system,single,triple in [('A100-13B',154.2,67.2),('A10G-7B',112.2,52.8)]:
        assert triple<single<3*triple
        rows.append(dict(system=system,requests_per_minute=[single,triple],
                         completions_per_minute=[single,round(triple*3,1)]))
    # Different off-diagonal terms expose a repeated label in the source drawing.
    x = [[1,2],[3,4]]
    def right(w):
        steps = [[[x[i][k]*w[k][j] for j in range(2)] for i in range(2)] for k in range(2)]
        return [[steps[0][i][j]+steps[1][i][j] for j in range(2)] for i in range(2)]
    y = right([[5,6],[7,8]])
    duplicate = right([[5,7],[7,8]])
    assert y==[[19,22],[43,50]] and duplicate==[[19,23],[43,53]]
    return dict(pipeline_busy=busy,unused=free,rates=rows,intended=y,repeated_label=duplicate)


def main():
    with cache.detached():
        batch = MixedBatch(__file__,'llm-deploy-export-20261214',PRIOR,
                           [*range(1201,1215),*range(1216,1236)],[1215],'gif',REPO)
        assert batch.before['by_repository'][REPO]==35
        seen = {r['row'] for f in batch.ledgers for r in sme.rows(sme.D/f)}
        assert all(i in seen or i in batch.ids or i in batch.other for i in range(1140,1236))
        proof = dict(local=two_cpu(),arithmetic=charts(),measured_gpu=False,
                     gloo=False,cache=sme.digest(Path(cache.__file__).read_bytes()))
        batch.finish_mixed(animation,proof,35)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--child':
        worker(1,Path(sys.argv[2]))
    else:
        main()
