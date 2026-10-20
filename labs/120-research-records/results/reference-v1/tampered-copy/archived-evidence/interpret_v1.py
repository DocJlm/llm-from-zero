"""Conditional normal-model arithmetic, not a generic judge of failed research."""
from pathlib import Path
from statistics import NormalDist
import argparse,hashlib,json,math,platform,sys

def finite_number(x):
    return type(x) in (int,float) and math.isfinite(x)

def strictly_inside(interval,bounds):
    return interval[0]>bounds[0] and interval[1]<bounds[1]

def normal_case(estimate,known_se,bounds=(-0.2,0.2),alpha=0.05):
    if not all(finite_number(x) for x in [estimate,known_se,alpha,*bounds]):
        raise ValueError("finite_numeric_values_required")
    if known_se<=0 or len(bounds)!=2 or not bounds[0]<0<bounds[1]:
        raise ValueError("positive_known_se_and_bounds_around_zero_required")
    if not 0<alpha<0.5 or not 0<1-alpha/2<1:
        raise ValueError("alpha_outside_supported_float_range")
    normal=NormalDist();critical_zero=normal.inv_cdf(1-alpha/2);critical_equivalence=normal.inv_cdf(1-alpha)
    ci_zero=[estimate-critical_zero*known_se,estimate+critical_zero*known_se]
    ci_equivalence=[estimate-critical_equivalence*known_se,estimate+critical_equivalence*known_se]
    z_zero=estimate/known_se;z_lower=(estimate-bounds[0])/known_se;z_upper=(estimate-bounds[1])/known_se
    if not all(math.isfinite(x) for x in [*ci_zero,*ci_equivalence,z_zero,z_lower,z_upper]):
        raise ValueError("derived_value_outside_float_range")
    # erfc evaluates the small tail directly, avoiding 1 - cdf(large_z).
    p_zero=math.erfc(abs(z_zero)/math.sqrt(2))
    p_lower=0.5*math.erfc(z_lower/math.sqrt(2))
    p_upper=0.5*math.erfc(-z_upper/math.sqrt(2))
    nonzero=ci_zero[0]>0 or ci_zero[1]<0
    equivalent=strictly_inside(ci_equivalence,bounds)
    # Near a floating-point cutoff, expose uncertainty in numerical classification.
    near_pair=lambda a,b:abs(a-b)<=64*math.ulp(max(abs(a),abs(b),known_se))
    near_zero=any(near_pair(x,0.0) for x in ci_zero)
    near_equivalence=near_pair(ci_equivalence[0],bounds[0]) or near_pair(ci_equivalence[1],bounds[1])
    near=near_zero or near_equivalence
    quadrant={
        (False,False):"undetermined",
        (False,True):"equivalent_not_nonzero",
        (True,False):"nonzero_not_equivalent",
        (True,True):"nonzero_and_equivalent"
    }[(nonzero,equivalent)]
    return {
        "estimate":estimate,"known_se":known_se,"alpha":alpha,"bounds":list(bounds),
        "zero_test":{"critical":critical_zero,"interval_level":1-alpha,"interval":ci_zero,"z":z_zero,"p":p_zero,"reject":None if near_zero else nonzero},
        "equivalence_test":{"critical":critical_equivalence,"interval_level":1-2*alpha,"interval":ci_equivalence,
            "z_lower":z_lower,"z_upper":z_upper,"p_lower":p_lower,"p_upper":p_upper,"p_max":max(p_lower,p_upper),
            "reject_union_null":None if near_equivalence else equivalent},
        "near_numeric_boundary":near,
        "quadrant":"boundary_requires_precision_review" if near else quadrant,
        "scope":"conditional normal-model illustration; supplied uncertainty and margins, not estimated from model outcomes"
    }

def analyze(data):
    if data.get("schema")!="failure-evidence-normal-scenarios-v1" or data.get("provenance")!="author_assumptions_not_observed_model_data":
        raise ValueError("teaching_assumptions_required")
    cases=data.get("cases",[])
    if not cases or len({c["id"] for c in cases})!=len(cases):raise ValueError("nonempty_unique_case_ids_required")
    return [dict(id=c["id"],title=c["title"],**normal_case(c["estimate"],c["known_se"],data["equivalence_bounds"],data["alpha"])) for c in cases]

def run(input_path,output_path):
    input_path=Path(input_path);output_path=Path(output_path)
    if output_path.exists():raise FileExistsError("output_must_be_new")
    original=input_path.read_bytes();data=json.loads(original)
    cases=analyze(data)
    report={"schema":"failure-evidence-conditional-report-v1","input_provenance":data["provenance"],"assumption":data["assumption"],"unit":data["unit"],"cases":cases,
        "runtime":{"python":sys.version,"implementation":platform.python_implementation()},
        "sources":{"input_sha256":hashlib.sha256(original).hexdigest(),"script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "observations_collected":False,"model_executed":False,"archived_experiments_rerun":False}
    output_path.mkdir(parents=True,exist_ok=False)
    (output_path/"input.json").write_bytes(original)
    (output_path/"interpret_v1.py").write_bytes(Path(__file__).read_bytes())
    (output_path/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True);parser.add_argument("--output",required=True)
    args=parser.parse_args();report=run(args.input,args.output)
    print(json.dumps([{"id":c["id"],"interval_95":c["zero_test"]["interval"],"interval_90":c["equivalence_test"]["interval"],"quadrant":c["quadrant"]} for c in report["cases"]],ensure_ascii=False,indent=2))
