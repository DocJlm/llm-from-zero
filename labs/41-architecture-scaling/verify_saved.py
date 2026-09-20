"""Independent stdlib re-calculation of saved arithmetic; no producer import."""
import argparse
import csv
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
DEFAULT=HERE/"runs/2026-09-20-cpu-v1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close(a,b):
    if not math.isclose(a,b,rel_tol=2e-12,abs_tol=1e-9):
        raise AssertionError((a,b))


def verify(folder: Path) -> dict:
    r=json.loads((folder/"report.json").read_text(encoding="utf-8"))
    config=json.loads((folder/"config.json").read_text(encoding="utf-8"))
    assert r["config"]==config
    for key,name in (("script_sha256","budgets.py"),("config_sha256","config.json"),("paper_fields_sha256","sources.json")):
        assert r["sources"][key]==digest(HERE/name),(key,"producer/source changed")
        if name!="budgets.py":
            assert (folder/name).read_bytes()==(HERE/name).read_bytes()
    m=r["matrix"]
    left,right=m["left"],m["right"]
    expected=[[sum(a*v for a,v in zip(row,col)) for col in zip(*right)] for row in left]
    assert expected==m["output"]==[[7,4],[16,13]]
    assert (m["multiplications"],m["additions"],m["arithmetic_operations"],m["usual_2mkn"])==(12,8,20,24)
    for index,row in enumerate(r["architectures"]):
        c=row["config"]
        d,V,L=c["width"],c["vocab"],c["layers"]
        q,k,a,b=c["query_heads"],c["kv_heads"],c["key_dim"],c["value_dim"]
        hidden=c["ffn_hidden"]
        shapes={"embedding.weight":[V,d],"positions.weight":[c["context"],d],"norm.scale":[d]}
        if not c["tied"]: shapes["head.weight"]=[V,d]
        for layer in range(L):
            block={"q.weight":[q*a,d],"k.weight":[k*a,d],"v.weight":[k*b,d],"o.weight":[d,q*b],
                   "up.weight":[hidden,d],"down.weight":[d,hidden],"norm1.scale":[d],"norm2.scale":[d]}
            if c["gated"]: block["gate.weight"]=[hidden,d]
            shapes.update({f"blocks.{layer}.{name}":shape for name,shape in block.items()})
        assert set(shapes)==set(row["parameter_listing"])
        for name,shape in shapes.items():
            assert row["parameter_listing"][name]=={"shape":shape,"numel":math.prod(shape)}
        unique=sum(math.prod(shape) for shape in shapes.values())
        assert unique==row["actual_unique_count"]==row["budget"]["unique_total"]==[684,750,828,768][index]
        assert row["embedding_head_same_object"]==c["tied"]
        assert row["logits_shape"]==[2,3,11] and row["finite_logits"] is True
        # Count each projection invocation from dimensions, including shared head.
        per_token=0
        for name,shape in shapes.items():
            if name.startswith("blocks.") and len(shape)==2:
                per_token += math.prod(shape)
        per_token += V*d
        B,T,S=(config["workload"][key] for key in ("batch","length","steps"))
        mat=2*B*T*per_token
        core=2*B*L*T*T*q*(a+b)
        ops=row["compute"]
        assert ops["forward_projection_matmul_flops"]==mat
        assert ops["forward_dense_attention_core_flops"]==core
        assert ops["forward_main_matmul_flops"]==mat+core
        assert ops["training_main_matmul_approx_flops"]==3*(mat+core)*S
        assert ops["six_unique_N_D_rough_flops"]==6*unique*B*T*S
        assert ops["six_matrix_uses_D_flops"]==6*per_token*B*T*S
        assert ops["processed_tokens_total"]==B*T*S
        bytes_per=config["workload"]["cache_bytes_per_scalar"]
        mem=row["storage"]
        assert mem["weight_bytes"]==bytes_per*unique
        assert mem["kv_bytes"]==B*L*T*k*(a+b)*bytes_per
        assert mem["fp32_adam_four_arrays_bytes"]==16*unique
    # An independently coded fixed-budget objective in dimensionless units.
    # Golden-section minimization does not use producer optimum/derivative.
    def f(logx):
        x=math.exp(logx)
        return 1+4/math.sqrt(x)+8/math.sqrt(10000/x)
    lo,hi=math.log(1),math.log(1000)
    gr=(math.sqrt(5)-1)/2
    for _ in range(160):
        u=hi-gr*(hi-lo)
        v=lo+gr*(hi-lo)
        if f(u)<f(v): hi=v
        else: lo=u
    numeric_x=math.exp((lo+hi)/2)
    assert abs(numeric_x-50)<1e-5
    opt=r["surface"]["optimum"]
    close(opt["N"],50e6); close(opt["D"],200e6)
    close(opt["loss"],1+8/math.sqrt(50))
    close(opt["compute"],6e16)
    with (folder/"surface.csv").open(encoding="utf-8",newline="") as f_csv:
        rows=list(csv.DictReader(f_csv))
    assert len(rows)==len(r["surface"]["grid"])==601
    for written,point in zip(rows,r["surface"]["grid"]):
        assert {key:float(value) for key,value in written.items()}==point
        N,D=point["N"],point["D"]
        close(6*N*D,6e16)
        close(point["loss"],1+4000/math.sqrt(N)+8000/math.sqrt(D))
    assert min(r["surface"]["grid"],key=lambda x:x["loss"])==r["surface"]["grid_minimum"]
    assert opt["loss"]<=r["surface"]["grid_minimum"]["loss"]+1e-12
    raised=r["surface"]["raised_floor_optimum"]
    close(raised["N"],50e6); close(raised["D"],200e6); close(raised["loss"],opt["loss"]+1)
    life=r["surface"]["lifecycle"]
    n,d=life["N"],life["D"]
    close(n,25e6); close(1+4000/math.sqrt(n)+8000/math.sqrt(d),opt["loss"])
    q=life["break_even_inference_tokens"]
    close(6*n*d+2*n*q,6e16+2*50e6*q)
    for row in r["repetition"]["rows"]:
        R=row["additional_epochs"]
        # Closed-form finite geometric sum vs producer's explicit summation.
        exact=100*(1-.75**(R+1))/(1-.75)
        close(row["effective_exact_geometric"],exact)
        close(row["effective_exponential_approx"],100*(1+3*(1-math.exp(-R/3))))
        close(row["presentations"],100*(R+1))
    for row in r["paper_arithmetic"]["budget_rows"]:
        actual=float(Decimal(6)*Decimal(str(row["N"]))*Decimal(str(row["D"])))
        close(row["six_N_D"],actual)
    assert [(row["N"],row["D"]) for row in r["paper_arithmetic"]["exponents"]]==[(.73,.27),(.50,.50),(.49,.51),(.46,.54)]
    assert r["paper_arithmetic"]["chinchilla_appendix_F_more_detailed_budget"]==6.3e23
    for row in r["paper_arithmetic"]["repetition_paper_effective_D"]:
        assert row["U"]==25e9 and row["D"]==row["U"]*row["epochs"]
        close(row["D_prime"],25e9*(1+15.387756*(1-math.exp(-(row["epochs"]-1)/15.387756))))
    old=r["lab28_readonly"]
    assert old["sha256"]==digest(HERE.parents[1]/old["path"])
    assert [x["actual"] for x in old["counts"]]==[1936,1880]
    assert all(x["actual"]==x["independent_formula"] for x in old["counts"])
    return {"passed":True,"report_sha256":digest(folder/"report.json"),"architectures":4,"surface_points":601,
            "independent_golden_section_x":numeric_x,"scope":"saved matrices/parameter shapes/FLOP and memory arithmetic/CSV/optimal surface/lifecycle/repetition/source identities; not a training or hardware benchmark"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path,nargs="?",default=DEFAULT)
    args=parser.parse_args()
    print(json.dumps(verify(args.path),ensure_ascii=False,indent=2))
