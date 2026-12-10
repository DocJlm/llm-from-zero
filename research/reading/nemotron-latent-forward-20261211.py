"""Exercise just the two published MoE methods with the chapter's small CPU fixtures."""
import ast
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

import torch

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "research/manifests/nemotron-releases-20261211.json"
READER = ROOT / "labs/179-strip-block-search/latent_routes.py"
DTYPE = torch.float64


def run():
    super_model, = [r for r in json.loads(INPUTS.read_bytes())["models"] if "3-Super-120B" in r["repo"]]
    artifact, = [r for r in super_model["files"] if r["path"] == "modeling_nemotron_h.py"]
    source = ROOT / ".references/nemotron-releases-20261211" / super_model["repo"].split("/")[-1] / artifact["path"]
    raw = source.read_bytes()
    assert sha256(raw).hexdigest() == artifact["sha256"]
    cls, = [n for n in ast.parse(raw).body if isinstance(n, ast.ClassDef) and n.name == "NemotronHMoE"]
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in ("moe", "forward")]
    assert [n.name for n in methods] == ["moe", "forward"]
    local = {"torch":torch}
    exec(compile(ast.Module(body=methods, type_ignores=[]), str(source), "exec"), local)
    toy = runpy.run_path(str(READER))
    torch.set_num_threads(1)

    class Expert(torch.nn.Module):
        def __init__(self, first):
            super().__init__()
            self.first = first
            self.down_proj = torch.nn.Linear(2, 2, bias=False, dtype=DTYPE)
            with torch.no_grad():
                self.down_proj.weight.copy_(torch.eye(2, dtype=DTYPE))

        def forward(self, z):
            a, b = z.unbind(-1)
            hidden = z if self.first else torch.stack((b, a-b), dim=-1)
            return self.down_proj(hidden.relu().square())

    def shared(x):
        return torch.stack((0*x[...,0], 0*x[...,0], 0*x[...,0], x[...,3]), dim=-1)

    def up(z):
        a, b = z.unbind(-1)
        return torch.stack((a,b,a-b,0*a),dim=-1)

    layer = SimpleNamespace(experts=[Expert(True),Expert(False)], fc1_latent_proj=lambda x:x[...,:2],
                            fc2_latent_proj=up, shared_experts=shared)
    layer.moe = lambda h, ids, scores: local["moe"](layer,h,ids,scores)
    rows = []
    grid = list(product((-1,0,1,2),repeat=4))
    for tokens, count in [(grid,1), (grid,2), ([(2,1,0,0)],1), ([(0,1,2,3)],1)]:
        def gate(x):
            full = x.reshape(-1,4)
            first = (full[:,2] > full[:,0]).long()
            ids = first[:,None] if count == 1 else torch.stack((first,1-first),dim=-1)
            weights = [1.] if count == 1 else [.75,.25]
            return ids,torch.tensor(weights,dtype=DTYPE).expand_as(ids)
        layer.gate = gate
        x = torch.tensor(tokens,dtype=DTYPE)[None,:,:]
        actual = local["forward"](layer,x).squeeze(0).tolist()
        expected = []
        for token in tokens:
            if count == 1:
                expected.append(toy["layer"](token))
                continue
            a,b,_,z = token
            outputs = [(max(0,a)**2,max(0,b)**2),(max(0,b)**2,max(0,a-b)**2)]
            i = toy["route"](token)
            u,v = [.75*s+.25*t for s,t in zip(outputs[i],outputs[1-i])]
            expected.append((u,v,u-v,z))
        error = max(abs(s-t) for a,b in zip(actual,expected,strict=True) for s,t in zip(a,b,strict=True))
        assert error == 0
        rows.append(dict(tokens=len(tokens),top_k=count,coordinates=len(tokens)*4,max_error=error))
    return dict(repo=super_model["repo"],revision=super_model["revision"],sha256=artifact["sha256"],
                methods={n.name:[n.lineno,n.end_lineno] for n in methods},device="cpu",torch=torch.__version__,
                reader_sha256=sha256(READER.read_bytes()).hexdigest(),runs=rows,
                scope="Original Super MoE forward and dispatch. Synthetic router, experts and projections. No checkpoint values or distributed transport.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    result = run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result["runs"])
