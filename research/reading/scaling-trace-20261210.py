"""Read primitive fields in a pinned NumPy training record; compare the units in the fitting scripts."""
import ast
from collections import Counter
from fractions import Fraction
from hashlib import sha1, sha256
import json
import math
from pathlib import Path
import pickletools

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = "datawhalechina/diy-llm"
COMMIT = "3afe8d3883167c1417d796f50c24e1f039f34a01"
PREFIX = "coursework/assignment3-scaling/"
FIELDS = ("step","tokens","flops","loss")


def records(raw):
    assert raw[:8] == b"\x93NUMPY\x01\x00"
    size = int.from_bytes(raw[8:10],"little")
    header = ast.literal_eval(raw[10:10+size].decode("ascii"))
    assert header["descr"] == "|O" and not header["fortran_order"]
    # Inspect literal dictionary fields in this exact file. Never execute array reconstruction.
    ops = [(op.name,arg) for op,arg,_ in pickletools.genops(raw[10+size:]) if op.name != "FRAME"]
    memo_count = 0
    names = {}
    rows = []
    entry = None
    for index,(op,arg) in enumerate(ops):
        if op == "MEMOIZE":
            previous, value = ops[index-1]
            if previous == "SHORT_BINUNICODE" and value in FIELDS:
                names[memo_count] = value
            memo_count += 1
        elif op == "EMPTY_DICT":
            assert entry is None
            entry = []
        elif entry is not None:
            if op == "SETITEMS":
                assert tuple(entry[::2]) == FIELDS and len(entry) == 8
                rows.append(dict(zip(entry[::2],entry[1::2],strict=True)))
                entry = None
            elif op == "BINGET":
                entry.append(names[arg])
            elif op in ("SHORT_BINUNICODE","BININT1","BININT2","BININT","BINFLOAT"):
                entry.append(arg)
            else:
                assert op == "MARK",op
    assert entry is None and len(rows) == header["shape"][0]
    return rows


def check():
    manifest = json.loads((HERE.parent/"manifests/datawhalechina--diy-llm.json").read_bytes())
    assert manifest["repository"]==REPO and manifest["commit"]==COMMIT
    entries={r["path"]:r for r in manifest["files"]}
    sources={}
    def load(name):
        path=PREFIX+name
        raw=(ROOT/".references"/REPO/path).read_bytes()
        blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert blob==entries[path]["blob_sha"] and len(raw)==entries[path]["bytes"]
        sources[name]=dict(path=path,blob=blob,sha256=sha256(raw).hexdigest(),bytes=len(raw))
        return raw
    data=records(load("ckpt/scaling_records_70M.npy"))
    assert all(type(r["step"]) is int and type(r["tokens"]) is int and r["tokens"]>0
               and type(r["flops"]) is float and r["flops"].is_integer() and math.isfinite(r["loss"]) for r in data)
    strides=Counter(after["step"]-before["step"] for before,after in zip(data,data[1:]))
    token_rates={Fraction(r["tokens"],r["step"]) for r in data}
    counts={Fraction(int(r["flops"]),6*r["tokens"]) for r in data}
    assert strides=={200:3555} and token_rates=={2048} and counts=={61830912}
    train=load("train.py").decode("utf8")
    fit=load("fit_scaling.py").decode("utf8")
    scaling=load("scaling.py").decode("utf8")
    predict=load("predict loss.py").decode("utf8")
    assert '"loss": loss_val' in train and "tokens_seen = step_t * args.batch_size * args.context_length" in train
    assert "return 6.0 * num_params * tokens_seen" in scaling
    assert "fit_chinchilla_scaling(flops, D_data, losses)" in fit and 'N_data = np.array([d["flops"]' in predict
    assert "((A * alpha) / (B * beta)) ** (1 / beta)" in scaling
    for name in ("ckpt/fix_N_70M.png","ckpt/optimal_curve_70M.png"):
        raw=load(name)
        assert raw.startswith(b"\x89PNG\r\n\x1a\n") and raw[12:16]==b"IHDR"
        sources[name]["dimensions"]=[int.from_bytes(raw[s:s+4],"big") for s in (16,20)]
    def offset(n):
        return [Fraction(1)+Fraction(4,n),Fraction(3,2)+Fraction(8,n*n)]
    assert offset(4)==[2,2] and offset(8)==[Fraction(3,2),Fraction(13,8)]
    # For A=4, B=alpha=beta=1 and N*D=16, compare the two stationary-ratio prescriptions.
    candidate_pairs=[(8,2),(2,8)]
    losses=[Fraction(4,n)+Fraction(1,d) for n,d in candidate_pairs]
    assert losses==[1,Fraction(17,8)]
    return dict(repository=REPO,commit=COMMIT,files=sources,records=len(data),first=data[0],last=data[-1],
                step_stride=200,tokens_per_step=2048,implied_parameters=61830912,
                loss_range=[min(r["loss"] for r in data),max(r["loss"] for r in data)],
                adjacent_increases=sum(b["loss"]>a["loss"] for a,b in zip(data,data[1:])),
                fixed_N_examples={str(n):[str(t) for t in offset(n)] for n in (4,8)},
                fixed_budget_examples=[dict(N=n,D=d,loss=str(v)) for (n,d),v in zip(candidate_pairs,losses,strict=True)],
                scope="既有作业文件的字段与拟合代码；计算量按 6ND 复算，未运行上游训练、拟合或生成曲线。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
