"""Small CPU-only causal model on the frozen arithmetic prompts. No pretrained weights."""
import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import platform
import sys
from time import perf_counter

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from protocol import HERE, MODES, SEEDS, digest, encoded, evaluation, example, inputs


class Layer(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm = nn.LayerNorm(64)
        self.qkv = nn.Linear(64, 192)
        self.out = nn.Linear(64, 64)
        self.ff = nn.Sequential(nn.LayerNorm(64), nn.Linear(64, 256), nn.GELU(), nn.Linear(256, 64))

    def forward(self, x):
        n, t, _ = x.shape
        q, k, v = self.qkv(self.norm(x)).view(n,t,3,4,16).permute(2,0,3,1,4).unbind()
        values = F.scaled_dot_product_attention(q, k, v, is_causal=True, dropout_p=0.)
        x = x + self.out(values.transpose(1,2).reshape(n,t,64))
        return x + self.ff(x)


class Predictor(nn.Module):
    def __init__(self):
        super().__init__()
        self.tokens = nn.Embedding(14,64)
        self.position = nn.Embedding(128,64)
        self.decoder = nn.Sequential(Layer(), Layer(), nn.LayerNorm(64), nn.Linear(64,7))

    def forward(self, ids):
        if not 1 <= ids.size(1) <= 128:
            raise ValueError("Expected 1 to 128 positions")
        return self.decoder(self.tokens(ids) + self.position(torch.arange(ids.size(1))))


def weight_hash(model):
    return digest(b"".join(encoded([name,list(t.shape),str(t.dtype)]) +
                           t.detach().contiguous().numpy().tobytes()
                           for name,t in sorted(model.named_parameters())))


def tensors(rows):
    ids, targets = zip(*rows)
    return torch.tensor(ids,dtype=torch.long), torch.tensor(targets,dtype=torch.long)


def loss(model, ids, targets):
    # The last input is the query x. Only its next-token distribution receives supervision.
    return F.cross_entropy(model(ids)[:, -1, :], targets, reduction="mean")


@torch.inference_mode()
def evaluate(model, spec):
    model.eval()
    before = weight_hash(model)
    results = []
    for mode,k in MODES:
        cases = list(evaluation(spec,mode,k))
        ids = torch.tensor([row[4] for row in cases],dtype=torch.long)
        logits = model(ids)[:, -1, :]
        if not torch.isfinite(logits).all():
            raise ArithmeticError("Non-finite evaluation logits")
        results.extend([[mode,k,*case,scores] for case,scores in zip(cases,logits.tolist(),strict=True)])
    after = weight_hash(model)
    if before != after:
        raise RuntimeError("Weights changed during evaluation")
    return before,after,results


def run(spec, batches, seed, folder, plan_hash):
    folder.mkdir()
    started = datetime.now(timezone.utc).isoformat()
    torch.manual_seed(seed)
    model = Predictor().float()
    initial = weight_hash(model)
    opt = torch.optim.Adam(model.parameters(),**spec["adam"])
    trace = []
    tick = perf_counter()
    model.train()
    for step,(ids,targets) in enumerate(batches,1):
        opt.zero_grad(set_to_none=True)
        ce = loss(model,ids,targets)
        if not torch.isfinite(ce):
            raise ArithmeticError(f"Nonfinite loss at {step}")
        ce.backward()
        opt.step()
        trace.append([step,(ids.size(1)-1)//2,ce.item()])
    seconds = perf_counter()-tick
    path = folder/"checkpoint.pt"
    torch.save(dict(seed=seed, step=step, plan_sha256=plan_hash, model=model.state_dict(),
                    adam=opt.state_dict(), rng=torch.get_rng_state()),path)
    restored = Predictor()
    state = torch.load(path, map_location="cpu", weights_only=True)
    restored.load_state_dict(state["model"],strict=True)
    if weight_hash(restored)!=weight_hash(model):
        raise RuntimeError("Checkpoint weights did not round-trip")
    before,after,results = evaluate(restored,spec)
    report = dict(seed=seed,started=started,train_seconds=seconds,steps=step,
                  parameters=sum(t.numel() for t in model.parameters()),
                  init_sha256=initial,before=before,after=after,checkpoint_sha256=digest(path.read_bytes()),
                  losses_sha256=digest(encoded(trace)),scores_sha256=digest(encoded(results)))
    (folder/"losses.json").write_bytes(encoded(trace))
    (folder/"scores.json").write_bytes(encoded(results))
    (folder/"receipt.json").write_bytes(encoded(report))
    print(f"seed={seed} steps={step} train_seconds={seconds:.3f} rows={len(results)}",flush=True)
    return report


def sanity():
    torch.manual_seed(99)
    model = Predictor().eval()
    ids = torch.tensor([[1,12,2,8,6],[1,12,2,9,0]])
    out = model(ids)
    torch.testing.assert_close(out[0,:3],out[1,:3],rtol=0,atol=0)
    torch.testing.assert_close(out[0,:3],model(ids[:1,:3])[0],rtol=1e-5,atol=1e-6)
    gold = torch.tensor([0,3])
    ce = loss(model,ids,gold)
    reference = sum(math.log(math.fsum(math.exp(s) for s in row))-row[label]
                    for row,label in zip(out[:,-1].tolist(),gold.tolist(),strict=True))/2
    if not math.isclose(ce.item(),reference,abs_tol=1e-6):
        raise ArithmeticError("Last-position loss mismatch")
    ce.backward()
    if not all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()):
        raise ArithmeticError("Invalid gradient")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out",type=Path,required=True)
    args.add_argument("--seed",type=int,choices=SEEDS)
    cli = args.parse_args()
    if cli.out.exists():
        args.error("choose a new output directory")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    spec,order = inputs(HERE/"frozen")
    batches = [tensors([example(spec["train"][t],q,xs) for t,q,xs in batch]) for batch in order]
    sanity()
    seeds = SEEDS if cli.seed is None else [cli.seed]
    cli.out.mkdir(exist_ok=False,parents=True)
    plan_hash = digest((HERE/"frozen/plan.json").read_bytes())
    report = dict(plan_sha256=plan_hash,order_sha256=spec["order_sha256"],python=platform.python_version(),
                  torch=str(torch.__version__),threads=torch.get_num_threads(),device="cpu",seeds=list(seeds),
                  source={n:digest((HERE/n).read_bytes()) for n in ["protocol.py","fit.py"]})
    (cli.out/"setup.json").write_bytes(encoded(report))
    for seed in seeds:
        run(spec,batches,seed,cli.out/str(seed),plan_hash)
    (cli.out/"complete.json").write_bytes(encoded(list(seeds)))


if __name__=="__main__":
    main()
