"""Recompute saved evidence using the independent scalar/Fraction oracle.

This does not call adaptation.build_report or the tensor quantization functions.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

import scalar_oracle as oracle

HERE=Path(__file__).resolve().parent
DEFAULT=HERE/"outputs/cpu-formal/report.json"

def compare(a,b,tol=1e-12):
    if isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b)
        for x,y in zip(a,b,strict=True):compare(x,y,tol)
    else:
        assert math.isfinite(a) and math.isfinite(b) and abs(a-b)<=tol,(a,b)

def restore_nf4(record):
    count=record["count"]
    codes=[v for byte in record["packed"] for v in (byte//16,byte%16)][:count]
    if record["double_quantized"]:
        st=record["scale_state"]
        scales=[v+st["offset"] for v in oracle.dequantize(st["codes"],st["scales"],st["codebook"],st["blocksize"])]
    else:scales=record["scales"]
    flat=oracle.dequantize(codes,scales,record["codebook"],record["blocksize"])
    return flat

def state(f,mode):
    return {k:([r for g in f["X"] for r in g] if k=="X" else copy.deepcopy(f[k+"_"+mode] if k.startswith("B") else f[k])) for k in oracle.KEYS}

def verify(path):
    r=json.loads(path.read_text(encoding="utf-8"))
    f=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    assert r["fixture"]==f
    for name,expected in r["sources"].items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==expected,name
    y=[v for row in f["labels"] for v in row]
    s=[f["alpha1"]/f["rank1"],f["alpha2"]/f["rank2"]]
    cases=[]
    for name,c in r["gradient_cases"].items():
        st=state(f,"initial" if name=="zero_B" else "diagnostic")
        masks=r["dropout"]["masks"] if name=="fixed_dropout" else None
        cases.append((name,c,st,masks))
    for name,c in r["quantized_network"].items():
        st=state(f,"diagnostic")
        for k,rec in r["quantized_state"][name].items():
            flat=restore_nf4(rec);width=rec["shape"][1]
            st[k]=[flat[i:i+width] for i in range(0,len(flat),width)]
        cases.append((name,c,st,None))
    coords=0;max_error=0.
    for name,c,st,masks in cases:
        out=oracle.network(st,y,s,masks,True)
        compare(out["loss"],c["loss"]);compare(out["logits"],c["logits"]);compare(out["preactivation"],c["preactivation"])
        numerical=oracle.difference(st,y,s,c["gradients"],masks)
        for k,gradient in c["gradients"].items():
            compare(gradient,out["gradients"][k])
            compare(numerical[k],c["finite_differences"][k])
            for ix in oracle.coordinates(gradient):
                error=abs(oracle.item(gradient,ix)-oracle.item(numerical[k],ix))
                max_error=max(max_error,error);coords+=1
                assert error<1e-7,(name,k,ix,error)
    for mode,run in r["steps"].items():
        before=state(f,"initial");assert run["before"]==before
        expected=oracle.network(before,y,s,backward=True)
        after=copy.deepcopy(before)
        for k in run["allowed"]:
            compare(run["gradients"][k],expected["gradients"][k])
            for ix in oracle.coordinates(after[k]):oracle.change(after[k],ix,-.05*oracle.item(expected["gradients"][k],ix))
        for k in after:compare(after[k],run["after"][k])
        compare(oracle.network(after,y,s)["loss"],run["loss_after"])
    # Reconstruct independently from the adapter-only/base/merged formats.
    nonzero=state(f,"diagnostic");base=state(f,"initial")
    expected=oracle.network(nonzero,y,s)["logits"]
    for mode,record in r["artifacts"].items():
        restored=copy.deepcopy(base);restored.update(record["state"])
        compare(oracle.network(restored,y,s)["logits"],expected)
    for key,real in (("quantization_hand",False),("quantization_real_blocks",True)):
        c=r[key]
        spec=f["double_quantization"]["real_block_case" if real else "hand_case"]
        if real:
            original=[]
            for i in range(spec["count"]):
                b=i//64;original.append((1/8+(b%19)/32+b/4096)*spec["pattern"][i%16])
            block,second=64,256
        else:
            original=[a*b for a in spec["scales"] for b in spec["weight_pattern"]];block=second=4
        assert original==c["original"]
        codes,scales=oracle.quantize(original,f["nf4"]["codes"],block)
        dq=oracle.double_quantize(scales,second)
        assert oracle.packed(codes)==c["nf4"]["packed"]==c["dq"]["packed"]
        decoded=oracle.dequantize(codes,scales,f["nf4"]["codes"],block)
        double=oracle.dequantize(codes,dq["restored"],f["nf4"]["codes"],block)
        compare(decoded,c["nf4_decoded"]);compare(double,c["dq_decoded"])
        compare(restore_nf4(c["dq"]),double)
        n=len(original)
        e1=[b-a for a,b in zip(original,decoded,strict=True)]
        e2=[b-a for a,b in zip(decoded,double,strict=True)]
        expected_error={"nf4_mse":math.fsum(v*v for v in e1)/n,"scale_mse":math.fsum(v*v for v in e2)/n,
                        "cross_term":2*math.fsum(a*b for a,b in zip(e1,e2,strict=True))/n,
                        "total_mse":math.fsum((b-a)**2 for a,b in zip(original,double,strict=True))/n}
        for name,val in expected_error.items():compare(val,c["error"][name])
    # Separate integer accounting, no call to the implementation's budget helper.
    cfg=f["budget_model"];L=cfg["layers"];d=cfg["d_model"];h=cfg["d_ff"];rank=cfg["rank"]
    shapes=([(d,d)]*4+[(h,d),(h,d),(d,h)])*L
    count=sum(a*b for a,b in shapes);adapters=sum(rank*(a+b) for a,b in shapes)
    sizes=[a*b for a,b in shapes];n1=[(n+63)//64 for n in sizes];n2=[(n+255)//256 for n in n1]
    quantized=sum((n+1)//2 for n in sizes)+sum(n1)+4*sum(n2)+4*len(shapes)
    floating=2*cfg["vocab"]*d+(2*L+1)*d
    mem=r["memory"]
    assert (count,adapters,floating)==(mem["quantized_parameters"],mem["adapter_parameters"],mem["floating_parameters"])
    assert quantized+2*floating+12*adapters==mem["static_core_bytes"]==4777392
    return {"status":"passed","report_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "source_sha_count":len(r["sources"]),"independent_gradient_coordinates":coords,
            "maximum_central_difference_error":max_error,
            "verified":["scalar forward/manual gradients/standard-library differences", "SGD parameter updates",
                        "artifact reconstruction", "NF4/DQ independent encoding and decoding", "error cross term", "integer memory budget"],
            "not_a_claim":["language-model quality", "GPU/paged optimizer measurements", "library checkpoint compatibility"]}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,default=DEFAULT);args=p.parse_args()
    print(json.dumps(verify(args.report),ensure_ascii=False,indent=2))
