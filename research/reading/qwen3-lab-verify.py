"""Independently verify integer ledgers and candidate subsets, then execute draft blocks."""
from fractions import Fraction
from itertools import combinations
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"labs/24-qwen3"
REPORT=ROOT/"research/reading/qwen3-lab-run-20260919/report.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_numbers(report):
    assert report["metadata"]["program_sha256"]==sha(LAB/"qwen3_evidence.py")
    assert report["metadata"]["sources_sha256"]==sha(LAB/"sources.json")
    assert report["metadata"]["weights_loaded"] is False
    for row in report["models"]:
        source=row["source"]
        file=LAB/source["file"]
        assert sha(file)==source["sha256"]
        c=json.loads(file.read_text())
        d,L,V=c["hidden_size"],c["num_hidden_layers"],c["vocab_size"]
        qwidth=c["num_attention_heads"]*c["head_dim"]
        kvwidth=c["num_key_value_heads"]*c["head_dim"]
        attention_shapes=[(qwidth,d),(kvwidth,d),(kvwidth,d),(d,qwidth)]
        attention=sum(rows*cols for rows,cols in attention_shapes)
        norms=sum([d,d,c["head_dim"],c["head_dim"]])
        experts=c.get("num_experts",1)
        chosen=c.get("num_experts_per_tok",1)
        I=c.get("moe_intermediate_size",c["intermediate_size"])
        one_expert=sum(rows*cols for rows,cols in [(I,d),(I,d),(d,I)])
        router=d*experts if c["model_type"]=="qwen3_moe" else 0
        tables=d*V
        if not c["tie_word_embeddings"]:tables+=d*V
        # Enumerate each repeated module instead of calling the lab's closed-form function.
        per_layer=attention+norms+router+sum(one_expert for _ in range(experts))
        total=tables+sum(per_layer for _ in range(L))+d
        active=tables+sum(attention+norms+router+sum(one_expert for _ in range(chosen)) for _ in range(L))+d
        p=row["parameters"]
        assert (p["total"],p["selected_path_with_full_tables"])==(total,active)
        for key,expected in {"attention_per_layer":attention,"norms_per_layer":norms,
                             "router_per_layer":router,"ff_per_layer":experts*one_expert,
                             "per_layer":per_layer,"tables":tables,"final_norm":d,
                             "non_embedding":total-tables}.items():
            assert p[key]==expected,(source["model"],key)
        memory=row["memory"]
        # K and V are separate caches in every layer.
        one_cache=memory["batch"]*memory["length"]*kvwidth*memory["kv_element_bytes"]
        cache=sum(one_cache+one_cache for _ in range(L))
        assert memory["kv_bytes"]==cache and memory["bf16_weight_bytes"]==2*total
        assert memory["kv_gib"]==cache/2**30
        assert memory["bf16_weight_gib"]==2*total/2**30
        assert memory["weight_plus_kv_gib"]==(2*total+cache)/2**30
    candidate=report["constructed_candidates"]
    for name in ["before","after"]:
        rows=candidate[name]
        mean=sum(Fraction(sum(x),len(x)) for x in rows)/len(rows)
        for k_text,metrics in candidate[name+"_metrics"].items():
            k=int(k_text)
            per_question=[]
            for outcomes in rows:
                selections=list(combinations(range(len(outcomes)),k))
                ok=sum(any(outcomes[i] for i in selected) for selected in selections)
                per_question.append(Fraction(ok,len(selections)))
            estimated=sum(per_question)/len(rows)
            assert metrics["question_mean_accuracy"]=={"fraction":str(mean),"value":float(mean)}
            assert metrics["subset_pass_at_k"]=={"fraction":str(estimated),"value":float(estimated)}
            assert metrics["per_question_pass_at_k"]==[str(p) for p in per_question]
    ratio=Fraction(1800,17920)
    saved=report["published_evidence"]["paper_table21"]
    assert saved["cost_ratio"]["fraction"]==str(ratio)
    assert saved["relative_reduction"]["fraction"]==str(1-ratio)
    assert "same off-policy" in saved["shared_start"]
    return {"models":8,"candidate_groups":2,"k_values":[1,2,4],
            "method":"independent shape products, repeated-module sums and explicit candidate subset enumeration"}


def main():
    report=json.loads(REPORT.read_text(encoding="utf-8"))
    replay=verify_numbers(report)
    results=[]
    answers={}
    targets={"model":"models","paper":"papers","lab":"labs"}
    for name,folder in targets.items():
        page=ROOT/f"research/reading/qwen3-drafts/{name}.md"
        if not page.exists():page=ROOT/f"docs/zh-cn/{folder}/qwen3.md"
        text=page.read_text(encoding="utf-8")
        answers[name]=text.count("<summary>展开解答</summary>")
        assert answers[name]==6
        for i,code in enumerate(re.findall(r"^```python\n(.*?)^```",text,re.M|re.S),1):
            with tempfile.TemporaryDirectory(prefix="qwen3-doc-block-") as tmp:
                path=Path(tmp)/"example.py";path.write_text(code,encoding="utf-8")
                run=subprocess.run([sys.executable,"-B","-X","utf8",str(path)],cwd=ROOT,
                                   capture_output=True,text=True,encoding="utf-8",timeout=60)
            assert run.returncode==0,run.stderr
            results.append({"page":name,"block":i,"stdout":run.stdout})
    assert len(results)==5
    tests=subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"check_examples.py")],cwd=ROOT,
                         capture_output=True,text=True,encoding="utf-8",timeout=60)
    assert tests.returncode==0,tests.stderr
    optional=ROOT/"research/reading/qwen3-lab-template-report.json"
    template=json.loads(optional.read_text(encoding="utf-8"))
    assert template["program_sha256"]==sha(LAB/"template_probe.py")
    cases=template["cases"]
    user="<|im_start|>user\n请解释token。<|im_end|>\n"
    assistant="<|im_start|>assistant\n"
    assert cases["default"]==user+assistant
    assert cases["hard_false"]==user+assistant+"<think>\n\n</think>\n\n"
    assert "/no_think" in cases["soft_no_think"] and "<think>" not in cases["soft_no_think"]
    assert "OLD_ONLY" not in cases["old_history"] and "答案" in cases["old_history"]
    output={"replay":replay,"blocks":results,"behavior_tests":tests.stderr,
            "answers":answers,"answer_scope":"18 containers counted; correctness assessed by manual reading, not this counter",
            "optional_template_scope":"previous actual two-file local load; saved outputs independently checked here",
            "report_sha256":sha(REPORT),"template_report_sha256":sha(optional),
            "program_sha256":sha(LAB/"qwen3_evidence.py"),
            "unverified":["model training/generation","GPU memory/throughput","website rendering"]}
    (ROOT/"research/reading/qwen3-lab-validation.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"replay":"passed","blocks":5,"behavior_checks":16,"answer_containers":18,
                      "report_sha256":output["report_sha256"]},ensure_ascii=False))


if __name__=="__main__":
    main()
