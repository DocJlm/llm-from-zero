"""Original exact-arithmetic study of action-only GAE and virtual group barriers.
No model, tokenizer, sampler, neural-network training or network requests.
"""
from __future__ import annotations
import argparse, hashlib, itertools, json, platform, sys, time
from fractions import Fraction as F
from pathlib import Path

def gae(values, rewards, gamma, lam, bootstrap=F(0)):
    if not values or len(values) != len(rewards):
        raise ValueError("nonempty values and equally sized rewards required")
    if not F(0) <= gamma <= F(1) or not F(0) <= lam <= F(1):
        raise ValueError("gamma and lambda must be in [0,1]")
    output = [F(0)] * len(values)
    tail, next_value = F(0), bootstrap
    for i in reversed(range(len(values))):
        delta = rewards[i] + gamma * next_value - values[i]
        tail = delta + gamma * lam * tail
        output[i] = tail
        next_value = values[i]
    return output

def closed_form(values, rewards, gamma, lam, bootstrap):
    deltas = [r + gamma * nxt - v for v, r, nxt in zip(values, rewards, values[1:] + [bootstrap])]
    return [sum(((gamma * lam) ** (j - i) * deltas[j] for j in range(i, len(values))), F(0))
            for i in range(len(values))]

def expand_trace(values, rewards, gaps, observation_value):
    if len(gaps) != len(values) - 1 or any(not isinstance(n, int) or n < 0 for n in gaps):
        raise ValueError("one nonnegative observation count per action gap")
    rows = []
    for i, (v, r) in enumerate(zip(values, rewards)):
        rows.append({"kind": "action", "value": v, "reward": r})
        if i < len(gaps):
            rows.extend({"kind": "observation", "value": observation_value, "reward": F(0)}
                        for _ in range(gaps[i]))
    return rows

def action_only(rows, gamma, lam, bootstrap):
    if any(row["reward"] != 0 for row in rows if row["kind"] == "observation"):
        raise ValueError("assign environment reward to its responsible action boundary before GAE")
    if any(row["kind"] not in ("action", "observation") for row in rows):
        raise ValueError("unknown row kind")
    chosen = [row for row in rows if row["kind"] == "action"]
    return gae([row["value"] for row in chosen], [row["reward"] for row in chosen], gamma, lam, bootstrap)

def wrong_loss_mask_only(rows, gamma, lam, bootstrap):
    all_adv = gae([r["value"] for r in rows], [r["reward"] for r in rows], gamma, lam, bootstrap)
    return [a for row, a in zip(rows, all_adv) if row["kind"] == "action"]

def variance(xs):
    mean = sum(xs, F(0)) / len(xs)
    return sum(((x - mean) ** 2 for x in xs), F(0)) / len(xs)

def pack(value):
    if isinstance(value, F):
        return {"fraction": str(value), "decimal": float(value)}
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [pack(v) for v in value]
    return value

def run():
    cases, invariance, naive_differences = [], 0, 0
    grid = itertools.product(itertools.product([F(-1,2),F(0),F(1,2)], repeat=3),
                             [F(-1),F(0),F(1)], [F(0),F(1,2),F(1)],
                             [F(9,10),F(1)], [F(0),F(1,4)])
    for values, reward, lam, gamma, bootstrap in grid:
        values = list(values); rewards = [F(0),F(0),reward]
        expected = closed_form(values, rewards, gamma, lam, bootstrap)
        assert gae(values,rewards,gamma,lam,bootstrap) == expected
        maximum = F(0)
        for gaps, obs_value in itertools.product([(0,0),(1,0),(0,1),(3,2)], [F(-8),F(0),F(8)]):
            trace = expand_trace(values,rewards,gaps,obs_value)
            actual = action_only(trace,gamma,lam,bootstrap)
            wrong = wrong_loss_mask_only(trace,gamma,lam,bootstrap)
            assert actual == expected
            invariance += 1
            error = max(abs(x-y) for x,y in zip(actual,wrong))
            maximum = max(maximum,error)
            naive_differences += bool(error)
            if gamma == lam == 1:
                assert wrong == actual  # telescoping is an instructive special case
        cases.append({"values":values,"last_reward":reward,"gamma":gamma,"lambda":lam,
                      "bootstrap":bootstrap,"advantage":expected,"max_naive_error":maximum})
    assert len(cases)==972 and invariance==11664
    trace = expand_trace([F(1,5),F(2,5)],[F(0),F(1)],(1,),F(8))
    skip = action_only(trace,F(1),F(9,10),F(0))
    wrong = wrong_loss_mask_only(trace,F(1),F(9,10),F(0))
    assert skip == [F(37,50),F(3,5)] and wrong == [F(723,500),F(3,5)]
    terminal = gae([F(1,5),F(2,5)],[F(0),F(0)],F(9,10),F(4,5),F(0))
    truncated = gae([F(1,5),F(2,5)],[F(0),F(0)],F(9,10),F(4,5),F(3,5))
    assert terminal==[F(-16,125),F(-2,5)] and truncated==[F(163,625),F(7,50)]
    # Fixed virtual completion events isolate the group barrier, not model/system throughput.
    durations=[(1,2,6,3),(3,1,2,8),(2,7,1,3),(1,4,9,2),(2,3,5,1),(4,1,2,6),(1,8,3,2),(5,2,1,4)]
    jobs=[]
    for group, ds in enumerate(durations):
        start=2*group; group_ready=start+max(ds)
        for sibling,duration in enumerate(ds):
            end=start+duration
            jobs.append({"id":4*group+sibling,"prompt":group,"start_tick":start,"end_tick":end,
                         "single_eligible":end,"group_eligible":group_ready,"group_wait":group_ready-end,
                         "single_version_lag":end//3-start//3,"group_version_lag":group_ready//3-start//3})
    batches={}
    for mode in ("single","group"):
        ordered=sorted(jobs,key=lambda j:(j[mode+"_eligible"],j["id"]))
        batches[mode]=[{"ids":[j["id"] for j in ordered[k:k+8]],
                        "ready_tick":max(j[mode+"_eligible"] for j in ordered[k:k+8])}
                       for k in range(0,len(ordered),8)]
    assert all(j["group_eligible"]>=j["single_eligible"] for j in jobs)
    assert sum(j["group_wait"] for j in jobs)>0 and len(batches["single"])==4
    returns=[F(0),F(1),F(2)]; prediction=[r+10 for r in returns]
    ev=1-variance([r-v for r,v in zip(returns,prediction)])/variance(returns)
    mse=sum(((r-v)**2 for r,v in zip(returns,prediction)),F(0))/3
    assert ev==1 and mse==100
    ratios=[F(1,5),F(3,10),F(1,2),F(7,10),F(4,5),F(1),F(3),F(4),F(5),F(6),F(7)]
    interval_rows=[{"ratio":r,"epsilon_reading_open":F(7,10)<r<F(6),
                    "endpoint_reading_open":F(3,10)<r<F(5),
                    "epsilon_reading_closed":F(7,10)<=r<=F(6)} for r in ratios]
    validation_cases=0
    for args in [([],[],F(1),F(1)),([F(0)],[F(0),F(1)],F(1),F(1)),
                 ([F(0)],[F(0)],F(-1),F(1)),([F(0)],[F(0)],F(1),F(2))]:
        try: gae(*args)
        except ValueError: validation_cases+=1
        else: raise AssertionError("invalid GAE arguments accepted")
    try: action_only([{"kind":"observation","value":F(0),"reward":F(1)}],F(1),F(1),F(0))
    except ValueError: validation_cases+=1
    else: raise AssertionError("observation reward accepted without allocation")
    assert validation_cases==5
    return pack({"scope":"exact original arithmetic and virtual events, not neural training or hardware benchmarks",
      "closed_form_cases":len(cases),"observation_invariance_comparisons":invariance,
      "naive_comparisons_with_different_results":naive_differences,"cases":cases,
      "hand_example":{"trace":trace,"skip":skip,"loss_mask_only":wrong},
      "bootstrap_example":{"true_terminal":terminal,"time_truncation_with_bootstrap":truncated},
      "virtual_jobs":jobs,"virtual_batch_size":8,"virtual_batches":batches,
      "virtual_version_clock":"floor(tick/3), fixed exogenous clock; no policy updated",
      "virtual_group_wait_sum":sum(j["group_wait"] for j in jobs),
      "equal_rollout_budget":{"rollouts":128,"single_prompts":128,"group_prompts":16,"group_size":8},
      "critic_diagnostic":{"returns":returns,"predictions":prediction,"explained_variance":ev,"mse":mse},
      "interval_ambiguity":interval_rows,"invalid_input_rejections":validation_cases,
      "model_calls":0,"backward_calls":0,"optimizer_steps":0,"random_draws":0,"GPU_calls":0})

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if not __debug__:parser.error("run without -O; arithmetic assertions are required")
    out=args.out.resolve()
    if out.exists():parser.error("output directory must not already exist")
    start=time.perf_counter();result=run();data=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
    out.mkdir(parents=True,exist_ok=False);(out/"results.json").write_bytes(data)
    provenance={"python":platform.python_version(),"platform":platform.platform(),"script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "results_sha256":hashlib.sha256(data).hexdigest(),"elapsed_seconds":time.perf_counter()-start,
                "command":sys.argv,"scheduler_units":"virtual ticks only","third_party_dependencies":[]}
    (out/"provenance.json").write_bytes((json.dumps(provenance,ensure_ascii=False,indent=2)+"\n").encode())
    print(json.dumps({"closed_form_cases":result["closed_form_cases"],"observation_comparisons":result["observation_invariance_comparisons"],
                      "virtual_group_wait_sum":result["virtual_group_wait_sum"],"results_sha256":provenance["results_sha256"]}))
if __name__=="__main__":main()
