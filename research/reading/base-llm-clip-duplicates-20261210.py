"""Run the original normalization, score and diagonal-loss expressions on controlled frozen embeddings."""
import ast
from hashlib import sha1, sha256
import json
import math
from pathlib import Path
from types import SimpleNamespace

import torch
from torch import nn

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE="code/C19/02_clip.py"


def verify():
    manifest=json.loads((ROOT/"research/manifests/datawhalechina--base-llm.json").read_bytes())
    entry,=(r for r in manifest["files"] if r["path"]==SOURCE)
    path=ROOT/".references/datawhalechina/base-llm"/SOURCE
    raw=path.read_bytes()
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
    original=ast.parse(raw)
    cls=next(n for n in original.body if isinstance(n,ast.ClassDef) and n.name=="CLIP")
    forward=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=="forward")
    loop,=(n for n in ast.walk(original) if isinstance(n,ast.For) and n.lineno>100)
    loss_nodes=[n for n in loop.body if 118<=n.lineno<=121]
    assert [n.targets[0].id for n in loss_nodes]==["targets","loss_i","loss_t","loss"]
    namespace={"torch":torch,"nn":nn,"device":"cpu"}
    exec(compile(ast.Module(body=[forward],type_ignores=[]),SOURCE,"exec"),namespace)
    loss_code=compile(ast.Module(body=loss_nodes,type_ignores=[]),SOURCE,"exec")
    torch.set_num_threads(1)
    embeddings=torch.eye(3,dtype=torch.float64)[[0,0,1,2]]
    same_class=torch.tensor([[a==b for b in "AABC"] for a in "AABC"])
    measurements=[]
    for scale in (2,8,20):
        log_scale=torch.tensor(math.log(scale),dtype=torch.float64,requires_grad=True)
        model=SimpleNamespace(image_encoder=nn.Identity(),text_encoder=nn.Identity(),logit_scale=log_scale)
        logits=namespace["forward"](model,embeddings,embeddings)
        namespace["logits"]=logits
        exec(loss_code,namespace)
        loss=namespace["loss"]
        mass_loss=(torch.logsumexp(logits,dim=1)-torch.logsumexp(logits.masked_fill(~same_class,-math.inf),dim=1)).mean()
        gradient,=torch.autograd.grad(loss,log_scale)
        q=math.exp(-scale)
        per_duplicate=math.log(2+2*q)
        per_single=math.log1p(3*q)
        expected=(per_duplicate+per_single)/2
        derivative=-scale/2*(q/(1+q)+3*q/(1+3*q))
        numeric=float(loss.detach())
        mass=float(mass_loss.detach())
        assert math.isclose(numeric,expected,abs_tol=4e-15,rel_tol=0)
        assert math.isclose(float(gradient),derivative,abs_tol=4e-15,rel_tol=0)
        assert math.isclose(numeric-mass,math.log(2)/2,abs_tol=4e-15,rel_tol=0)
        assert torch.equal(logits[:,0],logits[:,1])
        measurements.append(dict(scale=scale,source_diagonal_loss=numeric,independent_diagonal_loss=expected,
            class_mass_loss=mass,derivative_log_scale=float(gradient),independent_derivative=derivative))
    return dict(commit=manifest["commit"],source=SOURCE,git_blob=entry["blob_sha"],sha256=sha256(raw).hexdigest(),
                original_forward=[forward.lineno,forward.end_lineno],original_loss=[118,121],
                torch=str(torch.__version__),device="cpu",dtype="float64",class_ids=list("AABC"),measurements=measurements,
                limiting_diagonal_loss=math.log(2)/2,downloaded_weights=0,training_steps=0,
                scope="Source matrix scoring and bidirectional diagonal losses; provided unit-vector encodings stand in for both towers. Class-mass loss and derivative are separate controls.")


if __name__=="__main__":
    report=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["measurements"])
