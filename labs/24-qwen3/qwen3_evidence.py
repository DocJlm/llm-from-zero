"""Exact configuration arithmetic and constructed evaluation examples; no model loading."""
import argparse
from fractions import Fraction
import hashlib
import json
from math import comb
from pathlib import Path
import platform

HERE=Path(__file__).resolve().parent


def positive_integer(value,name):
    if type(value) is not int or value <= 0:
        raise ValueError(name+" must be a positive integer")
    return value


def parameter_ledger(c):
    keys=["hidden_size","num_hidden_layers","vocab_size","num_attention_heads","num_key_value_heads","head_dim","intermediate_size"]
    for key in keys:
        positive_integer(c[key],key)
    d,l,v,q,kv,h=(c[key] for key in keys[:6])
    if q%kv or type(c["tie_word_embeddings"]) is not bool or c["attention_bias"]:
        raise ValueError("this ledger requires integer Q/KV grouping, boolean tying and bias-free attention")
    attention=2*d*h*(q+kv)
    norms=2*d+2*h
    tables=v*d*(1 if c["tie_word_embeddings"] else 2)
    if c["model_type"]=="qwen3":
        i=c["intermediate_size"];experts=selected=1;router=0
    elif c["model_type"]=="qwen3_moe":
        if c["decoder_sparse_step"]!=1 or c["mlp_only_layers"]!=[]:
            raise ValueError("mixed dense/MoE layers require a different ledger")
        i=positive_integer(c["moe_intermediate_size"],"expert intermediate")
        experts=positive_integer(c["num_experts"],"expert count")
        selected=positive_integer(c["num_experts_per_tok"],"selected experts")
        if selected>experts:
            raise ValueError("cannot select more experts than exist")
        router=d*experts
    else:
        raise ValueError("only the two initial Qwen3 architectures are accounted for")
    feed_forward=3*d*i*experts
    layer=attention+norms+router+feed_forward
    total=tables+l*layer+d
    return {"hidden":d,"layers":l,"head_dim":h,"q_heads":q,"kv_heads":kv,
            "q_width":q*h,"kv_width":kv*h,"ff_width":i,"experts":experts,"selected":selected,
            "tied":c["tie_word_embeddings"],"tables":tables,"attention_per_layer":attention,
            "norms_per_layer":norms,"router_per_layer":router,"ff_per_layer":feed_forward,
            "per_layer":layer,"final_norm":d,"total":total,"non_embedding":total-tables,
            "selected_path_with_full_tables":tables+l*(attention+norms+router+3*d*i*selected)+d}


def memory_ledger(c,batch=1,length=32768,kv_bytes=2):
    for value,name in [(batch,"batch"),(length,"length"),(kv_bytes,"KV element bytes")]:
        positive_integer(value,name)
    p=parameter_ledger(c)
    weights=2*p["total"]
    cache=2*p["layers"]*batch*length*p["kv_heads"]*p["head_dim"]*kv_bytes
    return {"batch":batch,"length":length,"kv_element_bytes":kv_bytes,"bf16_weight_bytes":weights,
            "bf16_weight_gib":weights/2**30,"kv_bytes":cache,"kv_gib":cache/2**30,
            "weight_plus_kv_gib":(weights+cache)/2**30,
            "condition":"Only unique BF16 weights + unreplicated full GQA K/V; excludes all other runtime allocations."}


def candidate_score(outcomes,k):
    if not isinstance(outcomes,list) or not outcomes:
        raise ValueError("provide a nonempty outcome list")
    if any(type(x) is not int or x not in (0,1) for x in outcomes):
        raise ValueError("outcomes must be integer zero or one")
    positive_integer(k,"k")
    n=len(outcomes);correct=sum(outcomes)
    if k>n:
        raise ValueError("k cannot exceed recorded candidates")
    return Fraction(correct,n), 1-Fraction(comb(n-correct,k),comb(n,k))


def evaluate(rows,k):
    if not isinstance(rows,list) or not rows:
        raise ValueError("provide questions")
    averages=[];passes=[]
    for outcomes in rows:
        a,p=candidate_score(outcomes,k)
        averages.append(a);passes.append(p)
    return {"question_mean_accuracy":fraction_record(sum(averages)/len(rows)),
            "subset_pass_at_k":fraction_record(sum(passes)/len(rows)),
            "k":k,"questions":len(rows),"candidate_counts":[len(row) for row in rows],
            "per_question_accuracy":[str(a) for a in averages],
            "per_question_pass_at_k":[str(p) for p in passes]}


def fraction_record(value):
    return {"fraction":str(value),"value":float(value)}


def evidence_arithmetic():
    ratio=Fraction(1800,17920)
    return {"paper_table21":{"shared_start":"same off-policy-distilled Qwen3-8B checkpoint",
                "extra_rl_gpu_hours":17920,"extra_onpolicy_gpu_hours":1800,
                "cost_ratio":fraction_record(ratio),"relative_reduction":fraction_record(1-ratio),
                "scope":"math/code continuation experiments; teacher, pretraining and shared first stage not a complete cost ledger"},
            "paper_table22_thinking":{"stages":[2,3,4],
                "IFEval_strict_prompt":[73.0,78.4,85.0],
                "AIME24":[83.8,81.9,81.4],"LiveCodeBench_v5":[68.4,67.2,65.7]}}


def load_configs():
    manifest=json.loads((HERE/"sources.json").read_text(encoding="utf-8"))
    result=[]
    for row in manifest["configs"]:
        path=HERE/row["file"]
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row["sha256"]:
            raise ValueError("fixed config hash mismatch: "+row["model"])
        result.append((row,json.loads(raw)))
    return result


def run():
    config_rows=load_configs()
    before=[[0,0,0,0],[1,0,0,0],[1,1,0,0],[1,1,1,1]]
    after=[[0,0,0,0],[1,1,0,0],[1,1,1,0],[1,1,1,1]]
    return {"metadata":{"python":platform.python_version(),"stdlib_only":True,
                        "program_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                        "sources_sha256":hashlib.sha256((HERE/"sources.json").read_bytes()).hexdigest(),
                        "weights_loaded":False,"model_inference":False},
            "models":[{"source":row,"parameters":parameter_ledger(c),"memory":memory_ledger(c)} for row,c in config_rows],
            "constructed_candidates":{"label":"original teaching outcomes, not Qwen answers or measured benchmark scores",
                "before":before,"after":after,
                "before_metrics":{str(k):evaluate(before,k) for k in [1,2,4]},
                "after_metrics":{str(k):evaluate(after,k) for k in [1,2,4]}},
            "published_evidence":evidence_arithmetic()}


def save_report(directory,report):
    directory.mkdir(parents=True,exist_ok=False)
    with (directory/"report.json").open("x",encoding="utf-8") as handle:
        json.dump(report,handle,ensure_ascii=False,indent=2,allow_nan=False);handle.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="new directory; default writes nothing")
    args=parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output directory already exists")
    report=run()
    if args.output is not None:
        save_report(args.output,report)
    print(json.dumps({"models":len(report["models"]),
        "parameters_06b":report["models"][0]["parameters"]["total"],
        "mean_accuracy":report["constructed_candidates"]["before_metrics"]["4"]["question_mean_accuracy"],
        "pass_at_4":report["constructed_candidates"]["before_metrics"]["4"]["subset_pass_at_k"],
        "cost_ratio":report["published_evidence"]["paper_table21"]["cost_ratio"]},ensure_ascii=False))


if __name__=="__main__":
    main()
