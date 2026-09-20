"""Author transfer checks; one small standard-library chapter block, no Lab execution."""
import ast
import contextlib
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
CHAPTER=ROOT/"research/reading/grpo-course-1106.md"
REPORT=ROOT/"labs/62-group-relative-objectives/outputs/cpu-formal-v1/report.json"

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    if len(sys.argv)!=2:raise ValueError("Fresh result path required")
    out=Path(sys.argv[1])
    if out.exists():raise FileExistsError(out)
    raw=CHAPTER.read_bytes();text=raw.decode("utf-8")
    report=json.loads(REPORT.read_text(encoding="utf-8"))
    snippets=re.findall(r"```python\n(.*?)```",text,re.S)
    assert len(snippets)==1
    tree=ast.parse(snippets[0])
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):assert all(n.name=="math" for n in node.names)
        if isinstance(node,ast.ImportFrom):raise AssertionError("Unexpected import")
        if isinstance(node,ast.Call):
            name=node.func.attr if isinstance(node.func,ast.Attribute) else node.func.id if isinstance(node.func,ast.Name) else ""
            assert name not in {"open","write","save","step","backward","grad","sample","rand","exec","eval"}
    capture=io.StringIO();namespace={}
    with contextlib.redirect_stdout(capture):exec(compile(snippets[0],str(CHAPTER)+"#block1","exec"),namespace)
    actual=[ast.literal_eval(line) for line in capture.getvalue().splitlines()]
    groups={r["id"]:r for r in report["results"]["ordered_groups"]}
    expected=[groups["ABBC"]["statistics"]["advantages"]["sample_std_advantage"],
              groups["AAAA"]["statistics"]["advantages"]["sample_std_advantage"]]
    assert len(actual)==len(expected)
    for a,b in zip(actual,expected):
        assert len(a)==len(b)
        assert all(abs(x-y)<1e-12 for x,y in zip(a,b))
    answers=[]
    rewards=[F(1),F(0),F(0),F(0)];mean=sum(rewards)/4
    squared=sum((r-mean)**2 for r in rewards)
    assert (mean,squared/4,squared/3)==(F(1,4),F(3,16),F(1,4))
    answers.append({"exercise":1,"status":"passed","mean":str(mean),"population_variance":str(squared/4),"sample_variance":str(squared/3)})
    assert F(3,4)*F(4,3)==1
    for i,r in enumerate(rewards):assert r-(sum(rewards)-r)/3==F(4,3)*(r-mean)
    answers.append({"exercise":2,"status":"passed","self_mean_factor":"3/4","loo_factor":"4/3","semantic_review":"Identity survives filtering; original-measure unbiasedness needs its own conditions."})
    lengths=[2,3,3,5];assert sum(lengths)==13 and 20-sum(lengths)==7
    weights=[str(F(1,4*l)) for l in lengths]
    assert weights==["1/8","1/12","1/12","1/20"]
    answers.append({"exercise":3,"status":"passed","sequence_weights":weights,"group_weight":"1/13","fixed_weight":"1/20","padding":7})
    values=[]
    for advantage in [2,-2]:
        for high in [F(6,5),F(32,25)]:
            ratio=F(5,4);value=min(ratio*advantage,min(max(ratio,F(4,5)),high)*advantage)
            slope=advantage if not ((advantage>0 and ratio>high) or (advantage<0 and ratio<F(4,5))) else 0
            values.append([advantage,str(high),str(value),slope])
    assert [r[2] for r in values]==["12/5","5/2","-5/2","-5/2"]
    assert [r[3] for r in values]==[0,2,-2,-2]
    answers.append({"exercise":4,"status":"passed","rows_adv_upper_value_slope":values})
    budget=report["results"]["metadata"]["flow"]["budget"]
    assert budget["generated"]=={"groups":6,"responses":24,"response_tokens":78}
    assert sum(budget[k]["response_tokens"] for k in ["used","rejected_homogeneous","dropped_qualified_surplus"])==78
    assert sum(budget[k]["responses"] for k in ["used","rejected_homogeneous","dropped_qualified_surplus"])==24
    assert budget["used"]["response_tokens"]==25 and 78-25==53
    assert report["results"]["metadata"]["cap_failure"]["budget"]["generated"]=={"groups":3,"responses":12,"response_tokens":37}
    answers.append({"exercise":5,"status":"passed","ledger":budget,"semantic_review":"Fixed synthetic tape, not model generation or GPU measurements."})
    shaped=[F(1),F(1,2),F(1,4),F(0)]
    all_mean=sum(shaped)/4;deleted_mean=sum(shaped[:3])/3
    assert (all_mean,deleted_mean,shaped[1]-all_mean,shaped[1]-deleted_mean)==(F(7,16),F(7,12),F(1,16),F(-1,12))
    assert report["results"]["metadata"]["length"]["mask_loss_evaluated"] is False
    answers.append({"exercise":6,"status":"passed","before_mean":str(all_mean),"after_mean":str(deleted_mean),"sign_coefficients":["1/16","-1/12"],"loss_not_evaluated":True})
    exact=report["results"]["exact_means"]
    expected_vectors={"sequence_sum_mean":["9/64","-3/32"],"loo":["3/16","-1/8"],
       "sequence_token_mean":["161/2560","-59/1280"],"fixed_length_mean":["9/320","-3/160"]}
    assert exact["true_gradient"]==["3/16","-1/8"]
    for k,v in expected_vectors.items():assert exact["means"][k]==v
    assert exact["determinants_vs_true"]["sequence_token_mean"]=="1/1280"
    assert text.count("<summary>展开详解</summary>")==6
    for p in ["labs/62-group-relative-objectives/run_lab.py","labs/62-group-relative-objectives/verify_saved.py"]:
        assert (ROOT/p).is_file()
    result={"status":"passed","created_utc":datetime.now(timezone.utc).isoformat(),
      "chapter_sha256":sha(raw),"report_sha256":sha(REPORT.read_bytes()),
      "snippet":{"sha256":sha(snippets[0].encode()),"executions":1,"stdout":capture.getvalue()},
      "six_answers":answers,"gradient_table_rows":5,"new_autograd_calls":0,"new_fd_coordinates":0,
      "optimizer_steps":0,"rollout_samples":0,
      "scope":"Author snippet and transcription checks; no Lab rerun, source paper rereading or website acceptance."}
    with out.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps(result,ensure_ascii=False))

if __name__=="__main__":main()

