"""Useful small mechanism checks, intentionally not scoring the main fixture."""
from __future__ import annotations
from copy import deepcopy
from fractions import Fraction as F
import itertools
import json

from mechanisms import add_delta, dare, disjoint_mean, forward, load_fixture, mean, probability_and_ce, q, task_arithmetic, ties, trim, validate_models
from oracle import decimal_metrics, named_forward


def run():
    passed=[]
    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        passed.append(name)
    def rejected(name, fn):
        try:
            fn()
        except (ValueError, KeyError, TypeError):
            passed.append(name)
        else:
            raise AssertionError(name)

    base=[F(3), F(-1), F(8)]
    sources=[[F(7), F(-2), F(5)], [F(1), F(2), F(11)], [F(4), F(1), F(9)]]
    check("terminal_mean_equals_one_over_n_task_sum", mean(sources) == task_arithmetic(base, sources, F(1,3)))
    check("lambda_scales_delta_only", add_delta([10,-2,7],[3,3,-3],F(1,2)) == (F(23,2),F(-1,2),F(11,2)))
    check("three_member_mean_uses_member_count", mean([[2],[4],[9]]) == (F(5),) and mean([mean([[2],[4]]),[9]]) == (F(6),))
    deltas=[[5,1,-4,0],[2,-3,-2,1],[-1,0,3,-5]]
    update, trace=ties(deltas,F(1,2))
    check("ties_exact_trim_and_coordinate_denominators", update == (F(7,2),F(-3),F(-4),F(-5)) and [r["denominator"] for r in trace["columns"]] == [2,1,1,1])
    check("trim_absolute_tie_uses_index", trim([1,-2,2,-2],F(1,2)) == ((F(0),F(-2),F(2),F(0)),[0,1,1,0]))
    check("trim_keep_zero_and_one", trim([1,-2],0)[0] == (0,0) and trim([1,-2],1)[0] == (1,-2))
    check("elect_mass_not_vote_count", disjoint_mean([[5],[-1],[-2]])[0] == (F(5),))
    check("zero_tie_and_all_zero_have_no_denominator", disjoint_mean([[2,0],[-2,0]]) == ((F(0),F(0)),[{"coordinate_index":0,"mass":"0","elected_sign":0,"accepted_source_indices":[],"denominator":0,"result":"0"},{"coordinate_index":1,"mass":"0","elected_sign":0,"accepted_source_indices":[],"denominator":0,"result":"0"}]))

    delta=[F(2),F(-1),F(3)]; x=[F(1),F(2),F(-1)]; p=F(1,4)
    outcomes=[]
    for mask in itertools.product((0,1), repeat=3):
        weight=(1-p)**sum(mask)*p**(3-sum(mask))
        values=dare(delta,p,list(mask))
        outcomes.append((weight, values, sum(a*b for a,b in zip(x,values))))
    means=[sum(w*v[j] for w,v,_ in outcomes) for j in range(3)]
    variances=[sum(w*(v[j]-means[j])**2 for w,v,_ in outcomes) for j in range(3)]
    output_mean=sum(w*z for w,_,z in outcomes)
    output_variance=sum(w*(z-output_mean)**2 for w,_,z in outcomes)
    check("dare_all_eight_unequal_probability_masks", sum(w for w,_,_ in outcomes) == 1 and means == delta and variances == [F(4,3),F(1,3),F(3)] and output_mean == -3 and output_variance == F(17,3))
    check("sparse_delta_leaves_dense_base", add_delta([2,3],dare([1,-1],F(1,2),[1,0])) == (4,3))
    check("dare_drop_zero_identity", dare([2,-3],0,[1,1]) == (2,-3))
    rejected("dare_drop_one_rejected", lambda:dare([1],1,[0]))
    rejected("dare_boolean_mask_rejected", lambda:dare([1],F(1,2),[True]))

    original=[1,0,0,1,0,0,1,-1,0]
    permuted=[0,1,1,0,0,0,-1,1,0]
    point=[1,0]
    check("hidden_permutation_same_function_but_mean_changes", forward(original,point) == forward(permuted,point) == 1 and forward(mean([original,permuted]),point) == 0)
    a=[1,0,0,0,0,0,2,0,0]; b=[3,0,0,0,0,0,0,0,0]
    check("logit_ensemble_differs_from_weight_mean", (forward(a,point)+forward(b,point))/2 == 1 and forward(mean([a,b]),point) == 2)
    check("lora_factor_average_not_delta_average", (F(1)*1+F(-1)*-1)/2 == 1 and ((F(1)-1)/2)**2 == 0)
    # New network, not one of the fixed candidates or dataset points.
    probe=[F(2,3),F(-1,5),F(4,7),F(3,8),F(-1,9),F(2,11),F(-3,4),F(5,6),F(7,13)]
    for point in ([F(2,7),F(-5,9)],[F(-4,5),F(1,3)]):
        check("named_matrix_oracle_"+str(len(passed)), forward(probe,point) == named_forward(probe,point))
    for z,y in ((F(1000),0),(F(-1000),1),(F(7,3),1)):
        actual=probability_and_ce(z,y); expected=decimal_metrics(z,y)
        check("stable_metric_oracle_"+str(len(passed)), all(abs(a-b) <= 1e-12*max(1,abs(b)) for a,b in zip(actual,expected)))

    fixture=load_fixture()  # Metadata only; never scored here.
    bad=deepcopy(fixture);bad["source_models"][0]["base_identity_sha256"]="0"*64
    rejected("foreign_base_identity_rejected",lambda:validate_models(bad))
    bad=deepcopy(fixture);bad["source_models"][0]["coordinate_order"][0:2]=["W01","W00"]
    rejected("coordinate_order_rejected",lambda:validate_models(bad))
    rejected("nonrational_value_rejected",lambda:q("NaN"))
    rejected("shape_broadcast_rejected",lambda:add_delta([1,2],[3],1))
    return {"status":"passed","count":len(passed),"checks":passed,"dare_enumeration":{"coordinate_means":[str(v) for v in means],"coordinate_variances":[str(v) for v in variances],"linear_mean":str(output_mean),"linear_variance":str(output_variance)},"scope":"Separate mechanism fixtures only. Approved main fixture read for metadata validation, no main model forward, candidate score, or heldout evaluation."}


if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
