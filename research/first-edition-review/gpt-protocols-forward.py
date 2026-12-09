"""Load trusted, newly trained local checkpoints. Recompute the logits without importing fit."""
from pathlib import Path
import json
import hashlib
from math import sqrt
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]/".references/gpt-protocols-20261209"
LAB = HERE.parents[1]/"labs/29-gpt-early/mod7"


def read(file):
    return json.loads(file.read_bytes())


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def predict(weights, ids):
    def linear(x, name):
        return x @ weights[name+".weight"].T + weights[name+".bias"]

    def norm(x, name):
        return F.layer_norm(x, (64,), weights[name+".weight"], weights[name+".bias"])

    t = ids.size(1)
    x = weights["tokens.weight"][ids] + weights["position.weight"][:t]
    blocked = torch.ones(t,t,dtype=torch.bool).triu(1)
    for i in (0,1):
        p = f"decoder.{i}."
        q,k,v = linear(norm(x,p+"norm"),p+"qkv").split(64,dim=-1)
        heads = []
        for start in range(0,64,16):
            a,b,c = [u[:,:,start:start+16] for u in (q,k,v)]
            scores = (a @ b.transpose(1,2))/sqrt(16)
            heads.append(scores.masked_fill(blocked,-torch.inf).softmax(-1) @ c)
        x = x + linear(torch.cat(heads,dim=-1),p+"out")
        x = x + linear(F.gelu(linear(norm(x,p+"ff.0"),p+"ff.1")),p+"ff.3")
    return linear(norm(x[:,-1],"decoder.2"),"decoder.3")


@torch.no_grad()
def audit():
    torch.set_num_threads(1)
    full = WORK/"full"
    runs = []
    for seed in ["11","23","37","53","71"]:
        run = full/seed
        info = read(run/"receipt.json")
        assert sha(run/"checkpoint.pt")==info["checkpoint_sha256"]
        state = torch.load(run/"checkpoint.pt",map_location="cpu",weights_only=True)
        assert state["seed"]==int(seed) and state["step"]==2000
        assert state["plan_sha256"]==sha(LAB/"frozen/plan.json")
        assert all(v["step"].item()==2000 for v in state["adam"]["state"].values())
        w = state["model"]
        assert sum(t.numel() for t in w.values()) == 109639
        hasher = hashlib.sha256()
        for name,t in sorted(w.items()):
            hasher.update((json.dumps([name,list(t.shape),str(t.dtype)],separators=(",",":"))+"\n").encode())
            hasher.update(t.contiguous().numpy().tobytes())
        assert hasher.hexdigest()==info["before"]==info["after"]
        rows = read(run/"scores.json")
        assert len(rows)==2352
        largest = 0
        for pos in range(0,len(rows),294):
            group = rows[pos:pos+294]
            ids = torch.tensor([r[-3] for r in group])
            saved = torch.tensor([r[-1] for r in group])
            current = predict(w,ids)
            largest = max(largest,(current-saved).abs().max().item())
            torch.testing.assert_close(current,saved,atol=1e-5,rtol=1e-5)
            assert torch.equal(current.argmax(-1),saved.argmax(-1))
        runs.append(dict(seed=int(seed),rows=len(rows),max_abs_logit_error=largest,
                         all_argmax_equal=True,weight_sha256=hasher.hexdigest()))
    repeat = WORK/"repeat11"/"11"
    first = full/"11"
    checked = {x:sha(first/x)==sha(repeat/x) for x in ("losses.json","scores.json")}
    a,b = [read(f/"receipt.json") for f in [first,repeat]]
    assert all(checked.values()) and all(a[k]==b[k] for k in ("init_sha256","before","after"))
    result = dict(torch=str(torch.__version__),runs=runs,repeat_seed=11,identical_files=checked,
                  repeat_training_seconds=b["train_seconds"],repeat_weight_sha256=b["after"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(sum(r["rows"] for r in runs),max(r["max_abs_logit_error"] for r in runs),checked)


if __name__=="__main__":
    assert __debug__
    audit()
