"""Exact teaching contrasts and an RNG-state demonstration; never a model benchmark."""
from pathlib import Path
from fractions import Fraction
import argparse,hashlib,json,platform,random,sys

SCHEMA="controlled-comparisons-author-table-v1"

def validate(data):
    if data.get("schema")!=SCHEMA or data.get("provenance")!="author_constructed_not_model_measurements":
        raise ValueError("author_fixture_identity_required")
    questions=data.get("questions",[])
    if not questions:raise ValueError("empty_questions")
    ids=[];parents={}
    for q in questions:
        if not isinstance(q,dict) or not isinstance(q.get("id"),str) or not q["id"] or not isinstance(q.get("parent"),str) or not q["parent"]:
            raise ValueError("invalid_question")
        if q["id"] in ids:raise ValueError("duplicate_question")
        ids.append(q["id"]);parents[q["id"]]=q["parent"]
    cells={}
    for c in data.get("cells",[]):
        if any(type(c.get(k)) is not int or c[k] not in [0,1] for k in ["a","b"]):
            raise ValueError("invalid_factor")
        key=(c["a"],c["b"])
        if key in cells:raise ValueError("duplicate_condition")
        scores=c.get("scores",{})
        if not isinstance(scores,dict) or set(scores)!=set(ids):raise ValueError("unmatched_question_ids")
        if any(type(x) is not int or x not in [0,1] for x in scores.values()):
            raise ValueError("complete_binary_scores_required")
        cells[key]=scores
    if set(cells)!={(0,0),(1,0),(0,1),(1,1)}:raise ValueError("four_conditions_required")
    return ids,parents,cells

def summarize(data,weighting="question"):
    ids,parents,cells=validate(data)
    groups=sorted(set(parents.values()))
    if weighting=="question":weights={q:Fraction(1,len(ids)) for q in ids}
    elif weighting=="parent":
        weights={q:Fraction(1,len(groups)*sum(parents[k]==parents[q] for k in ids)) for q in ids}
    else:raise ValueError("unknown_weighting")
    means={k:sum(weights[q]*values[q] for q in ids) for k,values in cells.items()}
    y00,y10,y01,y11=[means[k] for k in [(0,0),(1,0),(0,1),(1,1)]]
    contrasts={
        "a_at_b0":y10-y00,"a_at_b1":y11-y01,
        "b_at_a0":y01-y00,"b_at_a1":y11-y10,
        "a_balanced_average":((y10-y00)+(y11-y01))/2,
        "b_balanced_average":((y01-y00)+(y11-y10))/2,
        "interaction_difference_of_differences":y11-y01-y10+y00,
        "joint_vs_base":y11-y00,
        "sum_of_full_model_drops":(y11-y01)+(y11-y10)
    }
    return {
        "weighting":weighting,"question_count":len(ids),"parent_count":len(groups),
        "weights":{q:str(v) for q,v in weights.items()},
        "means":{f"{a}{b}":str(v) for (a,b),v in means.items()},
        "contrasts":{k:str(v) for k,v in contrasts.items()},
        "per_question_interaction":{q:cells[(1,1)][q]-cells[(0,1)][q]-cells[(1,0)][q]+cells[(0,0)][q] for q in ids}
    }

def rng_demo():
    def shared(n):
        rng=random.Random(0)
        initialization=[rng.random() for _ in range(n)]
        return {"initialization_draws":initialization,"augmentation_draws":[rng.random() for _ in range(3)]}
    def separate(n):
        init=random.Random(0);augment=random.Random(1)
        initialization=[init.random() for _ in range(n)]
        return {"initialization_draws":initialization,"augmentation_draws":[augment.random() for _ in range(3)]}
    a,b=shared(2),shared(3);c,d=separate(2),separate(3)
    return {
        "scope":"CPU standard-library state consumption only; draws are not model parameters, losses or scores",
        "shared_two_draws":a,"shared_three_draws":b,
        "separate_two_draws":c,"separate_three_draws":d,
        "shared_next_stream_equal":a["augmentation_draws"]==b["augmentation_draws"],
        "separate_next_stream_equal":c["augmentation_draws"]==d["augmentation_draws"],
        "independence_claim":False
    }

def run(input_path,output_path):
    input_path=Path(input_path);output_path=Path(output_path)
    if output_path.exists():raise FileExistsError("output_must_be_new")
    raw=input_path.read_bytes();data=json.loads(raw)
    report={
        "schema":"controlled-comparisons-report-v1",
        "scope":"exact author-table arithmetic and real CPU RNG-state demonstration; no model results or statistical inference",
        "question":summarize(data,"question"),"parent":summarize(data,"parent"),"rng":rng_demo(),
        "runtime":{"python":sys.version,"implementation":platform.python_implementation(),"platform":platform.platform()},
        "source":{"input_sha256":hashlib.sha256(raw).hexdigest(),"script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "model_executed":False,"training_executed":False,"confidence_interval":None
    }
    output_path.mkdir(parents=True,exist_ok=False)
    (output_path/"input.json").write_bytes(raw)
    (output_path/"compare_v1.py").write_bytes(Path(__file__).read_bytes())
    (output_path/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",required=True);parser.add_argument("--output",required=True)
    args=parser.parse_args();result=run(args.input,args.output)
    print(json.dumps({"question":result["question"]["contrasts"],"parent":result["parent"]["contrasts"],
        "shared_next_stream_equal":result["rng"]["shared_next_stream_equal"],
        "separate_next_stream_equal":result["rng"]["separate_next_stream_equal"]},ensure_ascii=False,indent=2))
