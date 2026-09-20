"""Check saved evidence without importing the tensor implementation."""
from fractions import Fraction as F
import math
import oracle


def close(actual,expected,tol=1e-12):
    if isinstance(expected,dict):
        if actual.keys()!=expected.keys(): raise AssertionError((actual.keys(),expected.keys()))
        for key in expected: close(actual[key],expected[key],tol)
    elif isinstance(expected,(list,tuple)):
        if len(actual)!=len(expected): raise AssertionError("Length mismatch")
        for a,b in zip(actual,expected): close(a,b,tol)
    elif isinstance(expected,str):
        if actual!=expected: raise AssertionError((actual,expected))
    elif not math.isfinite(float(actual)) or abs(float(actual)-float(expected))>tol:
        raise AssertionError((actual,expected,tol))


def check(data):
    labels=[]
    def compare(label,actual,expected,tol=1e-12):
        close(actual,expected,tol);labels.append(label)
    baseline=data["baseline"]
    for row,b in zip(baseline["rows"],[F(0),F(4,3),F(13,6),F(10)]):
        compare("baseline-"+str(b),row,oracle.baseline(b))
    compare("sixteen-iid-pairs",baseline["pairs"],oracle.pairs())
    compare("batch-baseline-expectations",{k:baseline[k] for k in ["self_mean_expectation","leave_one_out_expectation","per_sample_fit_expectation"]},{"self_mean_expectation":"5/18","leave_one_out_expectation":"5/9","per_sample_fit_expectation":"0"})
    if len(data["tree"])!=18: raise AssertionError("Tree setting count")
    expected_order=[(str(g),str(l),c) for g in [F(9,10),F(1)] for l in [F(0),F(4,5),F(1)] for c in oracle.ERRORS]
    compare("tree-setting-inventory",[[r["gamma"],r["lambda"],r["critic"]] for r in data["tree"]],expected_order)
    for row in data["tree"]:
        g,l=F(row["gamma"]),F(row["lambda"]);name=row["critic"]
        expected=oracle.tree(g,l,name)
        compare("tree-"+str(g)+"-"+str(l)+"-"+name,{k:row[k] for k in expected},expected)
    # Closed polynomial checks establish the target, not only two enumerations.
    for g in [F(9,10),F(1)]:
        selected=[r for r in data["tree"] if r["gamma"]==str(g) and r["critic"] in ["exact","common-child-error"]]
        compare("closed-gradient-and-common-error-"+str(g),[r["mean_start_discounted"] for r in selected],[oracle.closed_gradient(g)]*6)
    boundary=data["boundary"]
    compare("boundary-setting-inventory",[[r["kind"],r["lambda"]] for r in boundary["rows"]],[(k,str(l)) for k in ["terminal","truncated"] for l in [F(0),F(4,5),F(1)]])
    for row in boundary["rows"]:
        expected,mix=oracle.boundary(row["kind"],F(row["lambda"]))
        close(expected["advantage"],mix,0)
        compare("finite-sum-and-mixture-"+row["kind"]+"-"+row["lambda"],{k:row[k] for k in expected},expected)
    for name in ["correct","wrong_zero_tail","wrong_trace"]:
        compare("joined-"+name,boundary["joined"][name],oracle.joined(name))
    compare("missing-finite-tail-mass",boundary["wrong_finite_mixture"],F(99,500))
    compare("padding-preserves-valid-transitions",boundary["padding"],{"delta":[[F(-1,20),F(3,2),0],[F(-1,20),F(51,10),0]],"advantage":[[F(103,100),F(3,2),0],[F(1811,500),F(51,10),0]],"valid_count":4})
    compare("fixed-eight-actor-backward",data["actor"],oracle.actor())
    differences=oracle.finite_difference()
    for row in differences:
        if row["absolute_error"]>2e-8: raise AssertionError(row)
        compare("actor-finite-difference-"+str(row["coordinate"]),data["actor"]["loss_gradient"][row["coordinate"]],row["derivative"],2e-8)
    compare("shared-parameter-stop-gradient",data["shared"],oracle.shared())
    if len(labels)>80 or len(set(labels))!=len(labels): raise AssertionError("Check budget/duplicate labels")
    return {"status":"passed","check_count":len(labels),"checks":labels,"finite_differences":differences,"max_difference_error":max(r["absolute_error"] for r in differences),"optimizer_steps":0,"critic_fit_steps":0,"complete_tree_paths":72,"iid_ordered_path_pairs":16}
