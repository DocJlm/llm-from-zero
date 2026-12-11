"""Lab116: replay packaged arithmetic and the selected, hash-pinned Linear branch."""
import ast
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import urlopen
from zipfile import ZipFile

import torch
from torch import nn
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[2]
LAB=Path("labs/116-evidence-reading")
CACHE=ROOT/".references/lab116-recheck"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def arithmetic(root):
    pkg=ROOT/"docs/public/labs/116-evidence-reading/evidence-reading-v1.zip"
    with urlopen("http://127.0.0.1:4270/llm-from-zero/labs/116-evidence-reading/"+pkg.name, timeout=20) as r:
        archive=root/pkg.name
        archive.write_bytes(r.read())
    assert sha(pkg)==sha(archive)
    with ZipFile(archive) as z:
        assert z.testzip() is None and all(root in (root/f).resolve().parents for f in z.namelist())
        z.extractall(root)
    for f in ("reading-task-v1.json","my-reading-template.md","numeric-inputs-v1.json","check_arithmetic_v1.py"):
        assert sha(ROOT/LAB/f)==sha(root/LAB/f)
    args=[sys.executable,"-B","-S","-X","utf8",LAB/"check_arithmetic_v1.py",
          "--input",LAB/"numeric-inputs-v1.json","--output",LAB/"results/my-arithmetic"]
    saved=root/LAB/"results/my-arithmetic"
    report=saved/"report.json"
    r=run(args,cwd=root,check=True,capture_output=True)
    got=json.loads(r.stdout)
    assert got==json.loads(report.read_bytes())==json.loads((root/LAB/"results/reference-v1/arithmetic/report.json").read_bytes())
    assert sha(saved/"input.json")==sha(root/LAB/"numeric-inputs-v1.json")==got["input_sha256"]
    assert sha(saved/"check_arithmetic_v1.py")==sha(root/LAB/"check_arithmetic_v1.py")
    saved_hash=sha(report)
    assert run(args,cwd=root,capture_output=True).returncode!=0 and sha(report)==saved_hash
    snippet="""import sys,json
sys.path.insert(0,'labs/116-evidence-reading')
from check_arithmetic_v1 import formula_comparison as f
print(json.dumps([f(2,"18/25"),f(1,"9/25"),f(2,2)]))
"""
    rows=json.loads(run([sys.executable,"-B","-S","-c",snippet],cwd=root,capture_output=True,check=True).stdout)
    assert [r["from_definition"] for r in rows]==["9/25","9/25","1"]
    assert [r["printed_expression"] for r in rows]==["-7/50","9/25","1/2"]
    assert all(r["derived_expression"]==r["from_definition"] for r in rows)
    return dict(zip=sha(pkg),report=saved_hash,rates=got["rates"],table=got["table5_second_minus_first_percentage_points"],
                additional=rows,overwrite_rejected=True)


def linear(source):
    # Only the two visually checked class definitions, excluding even module imports.
    tree=ast.parse(source.read_bytes())
    nodes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ("LoRALayer","Linear")]
    assert [(n.name,n.lineno) for n in nodes]==[("LoRALayer",12),("Linear",90)]
    space={"nn":nn,"torch":torch,"F":F,"math":math}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_layers","exec"),space)
    cls=space["Linear"]
    inputs=torch.tensor([[1,2,3],[-1,1,2]],dtype=torch.float64)
    table=[]
    for merge in (False,True):
        for transpose in (False,True):
            torch.manual_seed(116)
            with patch.object(nn.init,"kaiming_uniform_",wraps=nn.init.kaiming_uniform_) as fn:
                layer=cls(3,2,r=2,lora_alpha=3,lora_dropout=0,merge_weights=merge,
                          fan_in_fan_out=transpose,bias=False,dtype=torch.float64)
            calls=[c for c in fn.call_args_list if c.args[0] is layer.lora_A]
            assert len(calls)==1 and calls[0].kwargs["a"]==math.sqrt(5)
            assert torch.count_nonzero(layer.lora_B)==0 and not layer.weight.requires_grad
            with torch.no_grad():
                weight=torch.tensor([[1,2,0],[3,0,1]],dtype=torch.float64)
                a=torch.tensor([[1,0,-1],[0,2,1]],dtype=torch.float64)
                b=torch.tensor([[2,-1],[1,1]],dtype=torch.float64)
                layer.weight.copy_(weight.T if transpose else weight)
                layer.lora_A.copy_(a)
                layer.lora_B.copy_(b)
                expected=inputs @ (weight+1.5*b@a).T
                states=[]
                for train in (True,False,False,True,True):
                    layer.train(train)
                    assert layer.merged==(merge and not train)
                    active=layer.weight.T if transpose else layer.weight
                    assert torch.equal(active,weight+1.5*b@a if layer.merged else weight)
                    assert torch.equal(layer(inputs),expected)
                    states.append(layer.merged)
                table.append(dict(merge=merge,transpose=transpose,states=states,output=expected.tolist(),
                                  uniform_calls_for_A=len(calls),B_initially_zero=True))
    return table

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(1)
    measured={}
    tasks=json.loads((ROOT/LAB/"reading-task-v1.json").read_bytes())
    for row in tasks["sources"]:
        key=row["id"]
        pages={"pineau-2021":[12,13],"lora-v2":[4,5,10,23,24]}.get(key,[])
        path=CACHE/(key+(".pdf" if pages else ".py"))
        assert sha(path)==row.get("pdf_sha256",row.get("sha256"))
        measured[key]=dict(version=row["version"],sha256=sha(path),bytes=path.stat().st_size,
                           pages={str(n):sha(CACHE/f"{key}-{n}.png") for n in pages})
    with TemporaryDirectory() as tmp:
        result=arithmetic(Path(tmp).resolve())
    checked=linear(CACHE/"loralib-fixed.py")
    counts=[6163,6468,5332]
    frac=Fraction(counts[0],sum(counts))
    out=dict(checker=sha(Path(__file__)),python=platform.python_version(),torch=str(torch.__version__),
             sources=measured,arithmetic=result,classes=["LoRALayer","Linear"],cases=checked,
             figure5=dict(counts=counts,yes_fraction=str(frac),approx=float(frac)),
             scope="Selected pages and source regions. Authored FP64 input and matrices, CPU. No timing, model score, historical code attribution or causal inference.")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(out,indent=2,ensure_ascii=False)+"\n").encode())
    print(result["rates"],result["table"],checked[0]["output"],out["figure5"])
