"""Read saved data; independently recompute scalar outputs, states and derivatives."""
import argparse
import copy
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path

import oracle

HERE=Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def error(a,b):
    if isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b)
        return max((error(x,y) for x,y in zip(a,b)),default=0.)
    return abs(a-b)


def values(f,mode="linear",mapping="positive"):
    x={n:copy.deepcopy(f[k]) for n,k in [("q","Q"),("k","K"),("v","V")]}
    if mode=="kda" or mapping=="elu_plus_one":
        offset=1.5 if mode=="kda" else 2
        for name in ["q","k"]:
            x[name]=[[[n-offset for n in row] for row in batch] for batch in x[name]]
    if mode=="kda":
        x["v"]=[[[n/3 for n in row] for row in batch] for batch in x["v"]]
        x.update(beta=copy.deepcopy(f["beta"]),logalpha=copy.deepcopy(f["logalpha"]),initial=copy.deepcopy(f["initial_S"]))
    return x


def verify(folder):
    report=json.loads((folder/"report.json").read_text(encoding="utf-8"))
    f=json.loads((folder/"fixture.json").read_text(encoding="utf-8"))
    assert sha(folder/"fixture.json")==sha(HERE/"fixture.json")==report["fixture_sha256"]
    assert sha(HERE/"linear_state.py")==report["program_sha256"]
    assert sha(HERE/"oracle.py")==report["oracle_sha256"]
    assert report["source_ids"]==f["sources"]
    assert report["valid_count"]==sum(map(sum,f["valid"]))==10
    assert report["objective_denominator"]==10*len(f["V"][0][0])==30
    # These two saved prefixes have one fixed contract, independently of their
    # numeric state. Check metadata before the more expensive scalar recompute.
    checkpoints={}
    for mode in ["linear","kda"]:
        saved=json.loads((folder/f"{mode}-checkpoint-3.json").read_text(encoding="utf-8"))
        expected={"schema":1,"mode":mode,"mapping":"positive","epsilon":0.0,
                  "dtype":"float64","program_sha256":report["program_sha256"],
                  "fixture_sha256":report["fixture_sha256"]}
        assert type(saved.get("schema")) is int, "checkpoint schema must be an integer"
        assert type(saved.get("epsilon")) in (int,float), "checkpoint epsilon must be numeric"
        assert all(saved.get(k)==v for k,v in expected.items()), "checkpoint identity/config mismatch"
        assert isinstance(saved.get("state"),dict), "checkpoint state must be an object"
        if mode=="kda":
            assert "z" not in saved["state"], "KDA checkpoint must not carry a normalization state"
        checkpoints[mode]=saved
    fractions=[]
    for t in [0,1,3]:
        ix=[j for j in range(t+1) if f["valid"][0][j]]
        weights=[sum(F(a)*F(b) for a,b in zip(f["Q"][0][t],f["K"][0][j])) for j in ix]
        row=[sum(w*F(f["V"][0][j][m]) for j,w in zip(ix,weights))/sum(weights) for m in range(3)]
        assert error([float(n) for n in row],report["linear"]["positive/eps=0"]["output"][0][t])<1e-15
        fractions.append([str(n) for n in row])
    assert fractions==[["2","0","1"],["6/7","12/7","1"],["5/6","19/12","4/3"]]
    errors={}
    for mapping in f["mappings"]:
        for eps in f["epsilons"]:
            name=f"{mapping}/eps={eps:g}"
            stored=report["linear"][name]
            x=values(f,mapping=mapping)
            out,state=oracle.linear(x,f,mapping,eps)
            e=max(error(out,stored["output"]),error(state["S"],stored["state"]["S"]),error(state["z"],stored["state"]["z"]))
            assert e<2e-12
            assert abs(oracle.objective(out,f["valid"])-stored["loss_probe"])<2e-12
            fd=oracle.finite_differences(x,f,"linear",mapping,eps,h=f["finite_difference_h"])
            ge=max(error(fd[n],stored["gradients"][n]) for n in x)
            assert ge<(2e-8 if mapping=="elu_plus_one" else 4e-9)
            errors[name]={"scalar_output_state":e,"all_coordinate_fd":ge}
    x=values(f,"kda");out,state=oracle.kda(x,f);stored=report["kda"]
    e=max(error(out,stored["output"]),error(state["S"],stored["state"]["S"]))
    assert e<2e-12
    fd=oracle.finite_differences(x,f,"kda",h=f["finite_difference_h"])
    ge=max(error(fd[n],stored["gradients"][n]) for n in x)
    assert ge<4e-9
    assert abs(oracle.objective(out,f["valid"])-stored["loss_probe"])<2e-12
    errors["kda"]={"scalar_output_state":e,"all_coordinate_fd":ge}
    # Independently recompute checkpoint prefix using only scalar oracle.
    for mode in ["linear","kda"]:
        saved=checkpoints[mode]
        assert saved["state"]["cursor"]==3
        small=copy.deepcopy(f)
        small["doc"]=[r[:3] for r in f["doc"]];small["valid"]=[r[:3] for r in f["valid"]]
        xx=values(f,mode)
        for n in xx:
            if n!="initial": xx[n]=[r[:3] for r in xx[n]]
        _, expected=oracle.linear(xx,small) if mode=="linear" else oracle.kda(xx,small)
        assert error(expected["S"],saved["state"]["S"])<2e-12
        if mode=="linear": assert error(expected["z"],saved["state"]["z"])<2e-12
        assert saved["state"]["current_doc"]==[10,20]
        assert saved["state"]["seen_doc_ids"]==[[10],[20]]
        assert saved["state"]["doc_valid_count"]==[2,3]
    return {"verified":True,"report_sha256":sha(folder/"report.json"),"verifier_sha256":sha(Path(__file__)),"independent_errors":errors,
            "exact_fraction_three_steps":fractions,
            "finite_difference_coordinates":468,"checkpoint_prefixes":2,
            "checkpoint_identity_fields":["schema","mode","mapping","epsilon","dtype","program_sha256","fixture_sha256","KDA has no z"],
            "scope":"Independent stdlib outputs, final/prefix states, probe loss, 468-coordinate finite differences and fixed checkpoint configuration; full disk continuation is separately tested by check_examples."}


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("folder",nargs="?",type=Path,default=HERE/"runs/cpu-fixed-v2")
    parser.add_argument("--output",type=Path);args=parser.parse_args();result=verify(args.folder.resolve())
    if args.output:
        with args.output.open("x",encoding="utf-8") as file:
            json.dump(result,file,ensure_ascii=False,indent=2);file.write("\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
