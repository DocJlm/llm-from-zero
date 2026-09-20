"""Behavior, independent finite differences, and all-output Jacobian checks."""
import argparse
import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import torch

import linear_state as m
import oracle


def near(a, b, tolerance=2e-12):
    a, b = torch.as_tensor(a, dtype=m.DTYPE), torch.as_tensor(b, dtype=m.DTYPE)
    error = m.max_error(a, b)
    assert error < tolerance, error
    return error


def rejected(fn):
    try:
        fn()
    except (ValueError, TypeError, KeyError):
        return
    raise AssertionError("invalid input unexpectedly accepted")


def jacobian_check(fixture, mode, method="error"):
    x = m.inputs(fixture, mode, gradients=True)
    names = list(x)
    y = m.chunked(x, fixture, mode, method=method)[0]
    forbidden, largest, allowed = 0, 0., 0.
    for b in range(y.shape[0]):
        for t in range(y.shape[1]):
            for c in range(y.shape[2]):
                gradients = torch.autograd.grad(y[b, t, c], tuple(x.values()), retain_graph=True, allow_unused=True)
                for name, g in zip(names, gradients):
                    if name == "initial" or g is None:
                        continue
                    for ib in range(g.shape[0]):
                        for it in range(g.shape[1]):
                            legal = (fixture["valid"][b][t] and fixture["valid"][ib][it]
                                and b == ib and fixture["doc"][b][t] == fixture["doc"][ib][it]
                                and (it == t if name == "q" else it <= t))
                            value = float(g[ib, it].abs().max())
                            if legal:
                                allowed = max(allowed, value)
                            else:
                                forbidden += g[ib, it].numel()
                                largest = max(largest, value)
    assert largest == 0 and allowed > .01
    return {"forbidden_entries": forbidden, "max_forbidden": largest, "nonzero_allowed_control": allowed}


def run_checks():
    torch.set_num_threads(1)
    f = m.read_fixture()
    results, count = {}, 0
    def passed(name, value=True):
        nonlocal count
        results[name] = value
        count += 1
    # Exact rational values, independently prescribed in the pre-run design.
    x = m.inputs(f)
    y, state = m.chunked(x, f)
    near(y[0, [0,1,3]], [[2,0,1],[6/7,12/7,1],[10/12,19/12,16/12]])
    passed("three_step_fractions")
    _, prefix = m.stream(x, f["doc"], f["valid"], stop=4)
    near(prefix["S"][0], [[4,5,6],[3,7,5]])
    near(prefix["z"][0], [4,4])
    passed("three_step_state")
    fd_errors = {}
    for mapping in f["mappings"]:
        for eps in f["epsilons"]:
            x = m.inputs(f, mapping=mapping, gradients=True)
            y, state = m.chunked(x, f, mapping=mapping, epsilon=eps)
            explicit, S, z = m.normalized_explicit(x, f["doc"], f["valid"], mapping, eps)
            near(y, explicit); near(torch.stack(state["S"]), S); near(torch.stack(state["z"]), z)
            gradient = torch.autograd.grad(m.objective(y, f["valid"]), tuple(x.values()), retain_graph=True)
            for chunks in f["chunk_plans"]:
                yc, sc = m.chunked(x, f, mapping=mapping, epsilon=eps, chunks=chunks)
                near(yc, y); near(torch.stack(sc["S"]), torch.stack(state["S"]))
                gc = torch.autograd.grad(m.objective(yc, f["valid"]), tuple(x.values()))
                for a, b in zip(gc, gradient): near(a, b)
            plain = {n: v.detach().tolist() for n, v in x.items()}
            fd = oracle.finite_differences(plain, f, "linear", mapping, eps)
            # ELU+1 is C1 at zero, not C2: centered difference has O(h)
            # error at this fixture's exact zero entries. Keep the fixed h.
            tolerance = 2e-8 if mapping == "elu_plus_one" else 4e-9
            fd_errors[f"{mapping}/{eps}"] = max(near(g, fd[n], tolerance) for n, g in zip(x, gradient))
    passed("four_linear_conditions_all_coordinate_fd_and_chunks", fd_errors)
    # ELU positive in real arithmetic, not necessarily in floating arithmetic.
    rejected(lambda: m.read_normalized(m.as_tensor([1,1]), torch.zeros(2,3,dtype=m.DTYPE), m.as_tensor([0,0]), 1e-6))
    extreme = {n:v.clone() for n,v in m.inputs(f, mapping="elu_plus_one").items()}
    extreme["q"][0,0] = -1000
    rejected(lambda: m.chunked(extreme, f, mapping="elu_plus_one", epsilon=1e-6))
    passed("empty_denominator_and_elu_rounding_rejected")
    x = m.inputs(f)
    for value in x.values(): value[~torch.tensor(f["valid"])] = -999
    near(m.chunked(x,f)[0], m.chunked(m.inputs(f),f)[0])
    kx=m.inputs(f,"kda")
    for name in ["q","k","v"]: kx[name][~torch.tensor(f["valid"])] = 0
    near(m.chunked(kx,f,"kda")[0],m.chunked(m.inputs(f,"kda"),f,"kda")[0])
    passed("padding_values_do_not_write_or_read")
    bad = copy.deepcopy(f); bad["doc"][0][-1] = 10
    rejected(lambda: m.chunked(m.inputs(f), bad))
    for field, value in [("doc", True), ("valid", 1)]:
        bad = copy.deepcopy(f); bad[field][0][0] = value
        rejected(lambda: m.chunked(m.inputs(f),bad))
    rejected(lambda: m.chunked(m.inputs(f), f, chunks=[2,3]))
    badx = m.inputs(f); badx["v"][0,0,0] = float("nan")
    rejected(lambda: m.chunked(badx, f))
    passed("input_identity_shapes_types_nonfinite_rejected")
    # Numerator adjoint: explicit prefix sums differ from forward/reverse scan.
    x = m.inputs(f, gradients=True); q,k,v = x.values()
    g = torch.arange(v.numel(),dtype=m.DTYPE).reshape(v.shape)/30-0.5
    numerator = []
    for b in range(2):
        rows = []
        for t in range(6):
            ix = [j for j in range(t+1) if f["valid"][b][j] and f["doc"][b][j]==f["doc"][b][t]] if f["valid"][b][t] else []
            rows.append(q[b,t] @ (k[b,ix].T @ v[b,ix]))
        numerator.append(torch.stack(rows))
    true = torch.autograd.grad((torch.stack(numerator)*g).sum(),tuple(x.values()))
    scan = m.numerator_gradients(q,k,v,g,f["doc"],f["valid"])
    passed("numerator_forward_reverse_adjoint",max(near(a,scan[n]) for n,a in zip(x,true)))
    passed("linear_full_jacobian",jacobian_check(f,"linear"))
    x = m.inputs(f,"kda",gradients=True)
    y, state = m.chunked(x,f,"kda")
    gradient = torch.autograd.grad(m.objective(y,f["valid"]),tuple(x.values()),retain_graph=True)
    largest = 0.
    for method in ["error","transition","ut"]:
        for chunks in f["chunk_plans"]:
            yc, sc = m.chunked(x,f,"kda",method=method,chunks=chunks)
            largest = max(largest,near(yc,y),near(torch.stack(sc["S"]),torch.stack(state["S"])))
            gc = torch.autograd.grad(m.objective(yc,f["valid"]),tuple(x.values()))
            largest = max(largest,max(near(a,b) for a,b in zip(gc,gradient)))
    passed("kda_three_methods_four_chunks_outputs_states_all_gradients",largest)
    plain = {n:v.detach().tolist() for n,v in x.items()}
    fd = oracle.finite_differences(plain,f,"kda")
    passed("kda_all_coordinate_independent_fd",max(near(g,fd[n],4e-9) for n,g in zip(x,gradient)))
    passed("kda_full_jacobian",jacobian_check(f,"kda"))
    passed("kda_ut_full_jacobian",jacobian_check(f,"kda","ut"))
    # Nonzero initial state changes only first documents; resets isolate next docs.
    zero = m.inputs(f,"kda"); zero["initial"].zero_()
    yz,_=m.chunked(zero,f,"kda")
    assert float((y[0,:2]-yz[0,:2]).detach().abs().max())>.01
    near(y[0,4:],yz[0,4:]); near(y[1,3:],yz[1,3:])
    passed("nonzero_initial_and_document_reset")
    q,k = m.as_tensor([.6,.8]),m.as_tensor([.6,.8])
    S,v = m.as_tensor([[2,-1],[1,3]]),m.as_tensor([-1,2])
    beta, logalpha=m.as_tensor(.7),m.as_tensor([.4,.9]).log()
    o, correct=m.kda_step(q,k,v,beta,logalpha,S)
    wrong=(torch.diag(logalpha.exp()) @ (torch.eye(2,dtype=m.DTYPE)-beta*torch.outer(k,k))) @ S+beta*torch.outer(k,v)
    error=m.max_error(correct,wrong)
    assert error>.1
    passed("wrong_decay_order_counterexample",{"correct":correct.tolist(),"wrong":wrong.tolist(),"max_error":error})
    scalar=m.as_tensor([.6,.6]).log()
    _,correct=m.kda_step(q,k,v,beta,scalar,S)
    other=torch.diag(scalar.exp()) @ (torch.eye(2,dtype=m.DTYPE)-beta*torch.outer(k,k)) @ S+beta*torch.outer(k,v)
    near(correct,other)
    passed("scalar_decay_linear_operators_commute_same_addend")
    _,s0=m.kda_step(q,k,v,m.as_tensor(0),logalpha,S)
    near(s0,logalpha.exp()[:,None]*S)
    _,written=m.kda_step(q,k,v,m.as_tensor(1),torch.zeros(2,dtype=m.DTYPE),S)
    near(k@written,v); near(m.as_tensor([-.8,.6])@written,m.as_tensor([-.8,.6])@S)
    passed("beta_zero_and_unit_key_overwrite_preserves_orthogonal")
    x = m.inputs(f,"kda"); x["logalpha"].zero_()
    a,_=m.chunked(x,f,"kda"); b,_=m.chunked(x,f,"kda",method="ut")
    near(a,b)
    passed("alpha_one_delta_special_case")
    # Disk serialization tests real files; report binds current program/fixture hashes.
    with tempfile.TemporaryDirectory(prefix="lab50-") as temp:
        for mode in ["linear","kda"]:
            x=m.inputs(f,mode)
            prefix,state=m.stream(x,f["doc"],f["valid"],mode,stop=3)
            p=Path(temp)/f"{mode}.json"; p.write_text(json.dumps(m.checkpoint(state,mode)),encoding="utf-8")
            payload=json.loads(p.read_text(encoding="utf-8"))
            restored=m.load_checkpoint(payload,f,mode)
            tail, restored=m.stream(x,f["doc"],f["valid"],mode,state=restored)
            full, fs=m.chunked(x,f,mode)
            near(torch.cat([prefix,tail],1),full); near(torch.stack(restored["S"]),torch.stack(fs["S"]))
            for key,value in [("fixture_sha256","wrong"),("mode","wrong"),("epsilon",1e-6)]:
                bad=copy.deepcopy(payload);bad[key]=value
                rejected(lambda:m.load_checkpoint(bad,f,mode))
            for key,value in [("cursor",2),("current_doc",[11,20]),("doc_valid_count",[3,3])]:
                bad=copy.deepcopy(payload);bad["state"][key]=value
                rejected(lambda:m.load_checkpoint(bad,f,mode))
        cmd=[sys.executable,"-X","utf8",str(m.HERE/"linear_state.py")]
        before=set(Path(temp).iterdir())
        default=subprocess.run(cmd,cwd=temp,capture_output=True,text=True,check=True)
        assert set(Path(temp).iterdir())==before
        assert json.loads(default.stdout)["output_dir"] is None
        out=Path(temp)/"run"
        subprocess.run(cmd+["--output-dir",str(out)],cwd=temp,capture_output=True,text=True,check=True)
        original=(out/"report.json").read_bytes()
        failed=subprocess.run(cmd+["--output-dir",str(out)],cwd=temp,capture_output=True,text=True)
        assert failed.returncode!=0 and "refusing to overwrite" in failed.stderr
        assert (out/"report.json").read_bytes()==original
    passed("disk_roundtrip_identity_rejection_foreign_cwd_no_default_write_refuse_overwrite")
    passed("underflow_negative_control",{"naive_torch_is_nan": bool(torch.isnan(torch.exp(m.as_tensor(-1001))/torch.exp(m.as_tensor(-1000)))),"exp_difference": math.exp(-1)})
    return {"checks":count,"results":results,"finite_difference_coordinates":4*84+132,
            "note":"Mechanism/derivative checks only; no LM training, GPU or performance benchmark."}


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args()
    result=run_checks()
    if args.output:
        with args.output.open("x",encoding="utf-8") as file:
            json.dump(result,file,ensure_ascii=False,indent=2,allow_nan=False);file.write("\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
