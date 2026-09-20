"""Behavior checks on fixed mechanisms, not a quality benchmark."""
import copy
import json
import math
import tempfile
from pathlib import Path

import torch
import adaptation as lab
import quantization as q
import scalar_oracle as oracle

def raises(fn):
    try:
        fn()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("expected an explicit rejection")

def flat(x):
    return [oracle.item(x, ix) for ix in oracle.coordinates(x)]

def close(a, b, atol=1e-12):
    assert len(flat(a)) == len(flat(b))
    assert max((abs(x-y) for x,y in zip(flat(a),flat(b),strict=True)), default=0) <= atol

def check(report=None):
    r = report or lab.build_report()
    f = lab.fixture(); initial = lab.values(f); nonzero = lab.values(f,"diagnostic")
    y, s = lab.labels(f), lab.scales(f)
    groups = []
    close(r["gradient_cases"]["zero_B"]["logits"][0], [.5,-.125,3/32])
    close(r["gradient_cases"]["zero_B"]["preactivation"][0], [7/8,-1/8,3/8,1/8])
    groups.append("first-row hand arithmetic and valid denominator")
    cases = list(r["gradient_cases"].values()) + list(r["quantized_network"].values())
    assert sum(c["coordinate_count"] for c in cases) == 335
    assert max(c["finite_difference_error"]["max_abs"] for c in cases) < 1e-7
    assert min(c["relu_margin"] for c in cases) > 1e-4
    groups.append("335 coordinates: torch vs scalar analytic vs standard-library differences")
    gz = r["gradient_cases"]["zero_B"]["gradients"]
    for n in (1,2):
        assert all(v == 0 for v in flat(gz[f"A{n}"]))
        assert any(v != 0 for v in flat(gz[f"B{n}"]))
        assert any(v != 0 for v in flat(r["gradient_cases"]["nonzero_B"]["gradients"][f"A{n}"]))
    assert all(v == 0 for g in r["double_zero_gradients"].values() for v in flat(g))
    groups.append("zero-B and both-zero initialization; first-layer B receives frozen-W2 path")
    for mode in ("full","lora"):
        a=r["steps"][mode]
        assert a["trainable_parameters"] == (35 if mode=="full" else 22)
        for key in lab.ALL:
            if key not in a["allowed"]:
                assert a["before"][key] == a["after"][key]
            else:
                before, grad, after = map(flat,(a["before"][key],a["gradients"][key],a["after"][key]))
                close(after,[v-.05*g for v,g in zip(before,grad,strict=True)])
    assert r["steps"]["full"]["loss_before"] == r["steps"]["lora"]["loss_before"]
    assert r["steps"]["lora"]["changed_arrays"] == ["B1","B2"]
    assert set(lab.BASE).issubset(r["steps"]["lora"]["none_gradients"])
    groups.append("one SGD step, allowed updates vs actual changes, frozen base no grad allocation")
    mb=r["microbatch"]
    assert mb["target_weighted"]["gradient_error"]["max_abs"] < 1e-12
    assert mb["wrong_mean_of_means"]["gradient_error"]["max_abs"] > .01
    assert abs(mb["target_weighted"]["loss"]-r["gradient_cases"]["nonzero_B"]["loss"])<1e-12
    groups.append("3+2 targets: weighted accumulation and wrong mean-of-means")
    for c in cases:
        assert all(v == 0 for v in c["gradients"]["X"][-1])
    changed=copy.deepcopy(nonzero);changed["X"][-1]=[100.,-200.,300.,-400.]
    assert oracle.network(changed,y,s)["loss"] == oracle.network(nonzero,y,s)["loss"]
    groups.append("padding row input gradient zero and no influence on other independent rows")
    scan=r["scale_scan"]
    for c in scan:
        scale=c["scale1"]
        close([v/scale for v in flat(c["B1_gradient"])],flat(scan[1]["B1_gradient"]))
        close([v/(scale*scale) for v in flat(c["delta_W1"])],flat(scan[1]["delta_W1"]))
        assert c["loss"] == scan[1]["loss"]
    groups.append("alpha/r: initial dB linear and first SGD merged increment quadratic")
    assert r["merge"]["eval_max_abs"] < 1e-12 and r["merge"]["fixed_dropout_max_abs"] > .01
    state=torch.tensor(r["dropout"]["generator_state"],dtype=torch.uint8)
    gen=torch.Generator(device="cpu");gen.set_state(state)
    assert torch.rand((6,4),dtype=torch.float64,generator=gen).tolist()==r["dropout"]["next_random"]
    groups.append("eval merge, fixed train dropout negative case, serialized generator state")
    assert all(v < 1e-12 for v in r["reconstruction_max_abs"].values())
    wrong=copy.deepcopy(initial);wrong["W1"][0][0]+=.01
    raises(lambda:lab.restore(r["artifacts"]["adapter_only"],wrong))
    raises(lambda:lab.restore(r["artifacts"]["merged_deployment"],initial,adding_adapter=True))
    groups.append("three artifact modes reconstruct; wrong base and double merge reject")
    assert sum(x["parameters"] for x in r["targets"]["fused_qv"])==16
    assert all(v==0 for row in r["targets"]["fused_delta"][4:8] for v in row)
    assert sum(x["parameters"] for x in r["targets"]["gqa"])==112
    raises(lambda:lab.target_plan({"Q":[4,4]},["Q","Q"],1))
    raises(lambda:lab.target_plan({"Q":[4,4]},[],1))
    raises(lambda:lab.target_plan({"Q":[4,4]},["missing"],1))
    groups.append("explicit targets, fused Q/V versus untouched K, GQA shapes")
    nf=f["nf4"]["codes"]
    tiny=q.quantize([-1.,0.,1.],nf)
    assert tiny["packed"]==[0x07,0xf7]
    close(q.dequantize(tiny).tolist(),[-1.,0.,1.])
    zero=q.quantize([0.]*7,nf,double=True)
    assert q.dequantize(zero).tolist()==[0.]*7
    same=q.quantize([-2.,2.]*8,nf,4,True,4)
    assert all(v==0 for v in same["scale_state"]["scales"])
    close(q.dequantize(same).tolist(),[-2.,2.]*8)
    groups.append("NF4 high/low nibbles, odd tail, zero blocks and equal scales")
    dynamic=q.dynamic_codebook().tolist();reference=oracle.dynamic_codebook()
    close(dynamic,reference,2e-16)
    assert len(dynamic)==256 and all(a<b for a,b in zip(dynamic,dynamic[1:]))
    assert dynamic[127]==0 and dynamic[-1]==1 and dynamic[0]>-1
    groups.append("256-value signed dynamic map Fraction oracle; not E4M3")
    for key in ("quantization_hand","quantization_real_blocks"):
        c=r[key];err=c["error"]
        assert c["oracle_max_abs"]<1e-12
        assert c["nf4"]["packed"] == c["dq"]["packed"]
        assert abs(err["total_mse"]-err["nf4_mse"]-err["scale_mse"]-err["cross_term"])<1e-15
        assert err["scale_mse"]>0 and err["cross_term"]<0
    assert r["quantization_hand"]["dq"]["scale_state"]["offset"]==15/4
    assert (r["quantization_real_blocks"]["scale_count"],r["quantization_real_blocks"]["second_scale_count"])==(258,2)
    groups.append("DQ mean/256 grouping/tail; independent decode and MSE cross term")
    for k in ("nf4","nf4_dq"):
        for weight,record in r["quantized_state"][k].items():
            restored=q.dequantize(json.loads(json.dumps(record)))
            assert list(restored.shape)==list(lab.SHAPES[weight])
        assert any(v!=0 for v in flat(r["quantized_network"][k]["gradients"]["X"]))
    assert r["quantized_network"]["nf4"]["loss"]==r["quantized_network"]["nf4_dq"]["loss"]
    groups.append("constant decoded base propagates dX; one-scale DQ has no additional error")
    for k in ("requantize_decoded_merged","quantize_original_merged"):
        assert r["quantized_merge"][k+"_logit_max_abs"]>.01
    groups.append("requantizing a merged base is not the floating adapter path")
    mem=r["memory"]
    assert (mem["quantized_parameters"],mem["floating_parameters"],mem["adapter_parameters"])==(3407872,526592,163840)
    assert mem["static_core_bytes"]==4777392 and mem["shared_codebook_bytes"]==1088
    assert mem["peak_memory_bytes"] is None
    assert len(mem["matrices"])==28 and len({x["target"] for x in mem["matrices"]})==28
    groups.append("conditional per-matrix payload budget, not a peak-memory measurement")
    # User-facing boundaries promised by this fixed lab.
    raises(lambda:lab.loss_sum(torch.zeros((2,3)),[0.,1.]))
    raises(lambda:lab.loss_sum(torch.zeros((2,3)),[True,1]))
    raises(lambda:lab.loss_sum(torch.zeros((2,3)),[0,3]))
    raises(lambda:lab.loss_sum(torch.zeros((2,3)),[-100,-100]))
    raises(lambda:lab.loss_sum(torch.tensor([[math.nan,0.,0.]]),[0]))
    invalid=copy.deepcopy(f);invalid["valid"][0][0]=False;raises(lambda:lab.labels(invalid))
    invalid_state=copy.deepcopy(initial);invalid_state["W1"]=[[0.]];raises(lambda:lab.tensors(invalid_state))
    groups.append("labels types/classes, all ignored, nonfinite, masks and shape reject")
    raises(lambda:q.quantize([],nf));raises(lambda:q.quantize([math.inf],nf));raises(lambda:q.quantize([1.],nf,0))
    raises(lambda:q.unpack([0x07],3));raises(lambda:q.unpack([0xff],1));raises(lambda:q.pack([16]))
    raises(lambda:q.decode_blocks([256],[1.],dynamic,64))
    missing=copy.deepcopy(tiny);del missing["shape"];raises(lambda:q.dequantize(missing))
    missing=copy.deepcopy(tiny);del missing["scales"];raises(lambda:q.dequantize(missing))
    groups.append("quantization shape/code/bytes/absmax metadata boundaries")
    with tempfile.TemporaryDirectory(prefix="lab53-") as tmp:
        out=Path(tmp)/"new";lab.save_report(r,out)
        loaded=json.loads((out/"report.json").read_text(encoding="utf-8"))
        assert loaded==r
        raises(lambda:lab.save_report(r,out))
    groups.append("new-directory save, full JSON round trip and refusal to overwrite")
    return {"status":"passed","groups":groups,"gradient_coordinates":335,
            "max_difference_error":max(c["finite_difference_error"]["max_abs"] for c in cases)}

if __name__=="__main__":
    print(json.dumps(check(),ensure_ascii=False,indent=2))
