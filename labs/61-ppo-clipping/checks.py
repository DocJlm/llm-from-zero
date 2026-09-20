"""Bounded numerical checks. Independent scalar oracle, no torch import."""
from fractions import Fraction as Q
import copy
import math
import oracle

LABELS=[
 "fixed-schema-support-six-events","old-probabilities-and-logp","ratio-two-calculations",
 "positive-advantage-table","negative-advantage-table","zero-advantage",
 "exact-one-sided-slopes","clip-only-counterexamples","aggregate-min-counterexample",
 "old-point-arrays-gradient","inside-arrays-gradient","mixed-arrays-gradient",
 "six-fixed-finite-differences","old-point-policy-gradient","old-data-stays-fixed",
 "old-advantage-detached","shared-platform-direction","outside-versus-platform",
 "padding-and-denominator","clip-is-not-hard-bound","kl-entropy-threshold-diagnostics",
 "negative-sample-kl","old-current-reference-roles","saved-positive-reconstruction",
 "reject-fixture-change","reject-old-parameter-change","reject-old-logp-change",
 "reject-saved-gradient-change","reject-runtime-budget-change","reject-source-schema-change",
 "reject-mask-denominator-change","refuse-output-overwrite"]


def close(actual,expected,tol=1e-12):
    if expected is None:
        assert actual is None,(actual,expected)
    elif isinstance(expected,bool):
        assert type(actual) is bool and actual==expected,(actual,expected)
    elif isinstance(expected,str):
        assert type(actual) is str and actual==expected,(actual,expected)
    elif isinstance(expected,dict):
        assert type(actual) is dict and actual.keys()==expected.keys(),(actual.keys(),expected.keys())
        for key in expected:close(actual[key],expected[key],tol)
    elif isinstance(expected,(list,tuple)):
        assert isinstance(actual,(list,tuple)) and len(actual)==len(expected)
        for a,b in zip(actual,expected):close(a,b,tol)
    else:
        assert not isinstance(actual,bool) and isinstance(actual,(int,float,Q))
        assert math.isfinite(float(actual)) and abs(float(actual)-float(expected))<=tol,(actual,expected,tol)


def numeric(data,fixture):
    labels=[]
    expected=oracle.expected()
    def checked(index,actual,want,tol=1e-12):
        close(actual,want,tol);labels.append(LABELS[index-1])
    packed=fixture["packed"]
    checked(1,[len(packed["x"]),[len(row) for row in packed["x"]],
               sum(sum(row) for row in packed["valid"]),packed["denominator"]],
              [2,[4,4],6,6])
    checked(2,[data["points"][0]["probability_a"],data["points"][0]["old_log_probability"]],
              [[[.5]*4]*2,[[math.log(.5)]*4]*2])
    comparisons=[]
    for row in data["points"]:
        for i in range(2):
            for j in range(4):
                p=row["probability_a"][i][j];a=packed["action_A_is_one"][i][j]
                comparisons.append([row["ratio"][i][j],math.exp(row["log_probability"][i][j]-math.log(.5)),
                                    (p if a else 1-p)/.5])
    checked(3,comparisons,[[v[0]]*3 for v in comparisons])
    checked(4,data["scalar"]["table"][:5],expected["scalar"]["table"][:5])
    checked(5,data["scalar"]["table"][5:],expected["scalar"]["table"][5:])
    checked(6,data["scalar"]["zero_advantage"],expected["scalar"]["zero_advantage"])
    # Exact rational quotients on linear segments; no floating FD at kinks.
    h=Q(1,1000);slopes=[]
    def rational_piece(r,a):
        return a*min(r,Q(6,5)) if a>0 else a*max(r,Q(4,5))
    for row in data["scalar"]["one_sided_slopes"]:
        a,r=Q(row["advantage"]),Q(row["ratio"]);at=rational_piece(r,a)
        left=(at-rational_piece(r-h,a))/h;right=(rational_piece(r+h,a)-at)/h
        slopes.append({"advantage":str(a),"ratio":str(r),"left":str(left),"right":str(right),
                       "differentiable":left==right})
    checked(7,data["scalar"]["one_sided_slopes"],slopes)
    checked(8,data["scalar"]["clip_only_wrong"],expected["scalar"]["clip_only_wrong"])
    checked(9,data["scalar"]["aggregate_min_wrong"],expected["scalar"]["aggregate_min_wrong"])
    for i in range(3):checked(10+i,data["points"][i],expected["points"][i])
    differences=copy.deepcopy(oracle.differences())
    assert len(differences)==6
    for row in differences:
        assert row["absolute_error"]<=2e-8,row
    checked(13,[r["derivative"] for r in differences],
               [g for row in data["points"] for g in row["loss_gradient"]],2e-8)
    # At old each score=a-.5; no ratio or clipped branch is used for this oracle.
    ordinary=[0.,0.]
    for i in range(2):
        for j in range(4):
            a,x,A,v=packed["action_A_is_one"][i][j],packed["x"][i][j],packed["advantages"][i][j],packed["valid"][i][j]
            g=-v*A*(a-.5)/6
            ordinary[0]+=g;ordinary[1]+=x*g
    checked(14,data["points"][0]["loss_gradient"],ordinary)
    checked(15,[row["old_log_probability"] for row in data["points"]],[[[math.log(.5)]*4]*2]*3)
    checked(16,data["detach"],expected["detach"])
    checked(17,data["shared_plateau"],expected["shared_plateau"])
    assert data["shared_plateau"]["probability_directional_derivative"]>0
    mixed=data["points"][2]
    checked(18,[mixed["clip_fraction"],mixed["plateau_fraction"]],[Q(4,6),Q(2,6)])
    selected=[(mixed["objective_terms"][i][j],packed["x"][i][j],packed["action_A_is_one"][i][j],
               packed["advantages"][i][j],mixed["ratio"][i][j],mixed["probability_a"][i][j])
              for i in range(2) for j in range(4) if packed["valid"][i][j]]
    grad=[0.,0.]
    for term,x,a,A,r,p in selected:
        if oracle.active(r,A):
            g=-A*r*(a-p)/6;grad[0]+=g;grad[1]+=x*g
    checked(19,[-sum(t[0] for t in selected)/6,grad,
                [mixed["objective_terms"][0][3],mixed["objective_terms"][1][3]]],
               [mixed["loss"],mixed["loss_gradient"],[0.,0.]])
    hard=data["counterexamples"]["hard_bound"]
    checked(20,hard,expected["counterexamples"]["hard_bound"])
    assert abs(hard[0]["objective"]-hard[1]["objective"])<1e-12
    assert hard[1]["full_old_current_kl"]>hard[0]["full_old_current_kl"] and hard[1]["ratios"][0]>1.2
    checked(21,[r["diagnostics"] for r in data["points"]],[r["diagnostics"] for r in expected["points"]])
    checked(22,data["counterexamples"]["negative_sample"],expected["counterexamples"]["negative_sample"])
    assert data["counterexamples"]["negative_sample"]["k1"]<0
    assert data["counterexamples"]["negative_sample"]["full_kl"]>0
    checked(23,data["counterexamples"]["reference_roles"],expected["counterexamples"]["reference_roles"])
    close(data["roles"],expected["roles"]);close(data["budget"],expected["budget"])
    assert labels==LABELS[:23]
    return {"status":"passed","check_count":32,"checks":LABELS.copy(),
            "finite_differences":differences,
            "max_finite_difference_error":max(row["absolute_error"] for row in differences),
            "optimizer_steps":0,"critic_fit_steps":0,"rollout_samples":0,"autograd_calls":5,
            "finite_difference_coordinates":6}
