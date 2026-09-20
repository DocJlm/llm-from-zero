"""Author checks for the fixed PPO chapter: one forward snippet, no backward."""
import ast
import contextlib
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
CHAPTER=ROOT/"research/reading/ppo-course-1105.md"
REPORT=ROOT/"labs/61-ppo-clipping/outputs/cpu-formal-v1/report.json"

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    if len(sys.argv)!=2:raise ValueError("Fresh result path required")
    output=Path(sys.argv[1])
    if output.exists():raise FileExistsError(output)
    raw=CHAPTER.read_bytes();text=raw.decode("utf-8")
    saved=json.loads(REPORT.read_text(encoding="utf-8"))
    snippets=re.findall(r"```python\n(.*?)```",text,re.S)
    assert len(snippets)==1
    tree=ast.parse(snippets[0])
    prohibited={"backward","grad","step","sample","multinomial","rand","randn","open","write","save"}
    for node in ast.walk(tree):
        if isinstance(node,ast.Call):
            name=node.func.attr if isinstance(node.func,ast.Attribute) else node.func.id if isinstance(node.func,ast.Name) else ""
            assert name not in prohibited,name
    buffer=io.StringIO();namespace={}
    with contextlib.redirect_stdout(buffer):
        exec(compile(snippets[0],str(CHAPTER)+"#python-1","exec"),namespace)
    mixed=saved["results"]["points"][2]
    actual=namespace["ratio"].detach().tolist()
    for row,want in zip(actual,mixed["ratio"]):
        for a,b in zip(row,want):assert abs(a-b)<1e-12
    assert int(namespace["valid"].sum().item())==6
    assert abs(namespace["loss"].item()-mixed["loss"])<1e-12
    assert all(namespace[key].shape==(2,4) for key in ["x","actions","advantages","valid","old_logp","logp","ratio","terms"])
    assert tuple(namespace["theta"].shape)==(2,) and namespace["loss"].ndim==0
    assert namespace["theta"].grad is None
    answers=[]
    ratio=F(3,10)/F(1,5);raw_term=ratio*2;clipped=min(raw_term,F(6,5)*2)
    assert (ratio,raw_term,clipped)==(F(3,2),3,F(12,5))
    answers.append({"exercise":1,"status":"passed","ratio":str(ratio),"raw":str(raw_term),"clipped":str(clipped)})
    rows=[]
    for advantage in [2,-2]:
        for r in [F(1,2),F(3,2)]:
            bound=min(max(r,F(4,5)),F(6,5))
            value=min(r*advantage,bound*advantage)
            active=(advantage>0 and r<F(6,5)) or (advantage<0 and r>F(4,5))
            rows.append([advantage,str(r),str(value),advantage if active else 0])
    assert [row[2] for row in rows]==["1","12/5","-8/5","-3"]
    assert [row[3] for row in rows]==[2,0,0,-2]
    answers.append({"exercise":2,"status":"passed","rows_adv_ratio_value_slope":rows})
    ratios=[F(1),F(1),F(3,2),F(1,2),F(9,5),F(1,5)]
    adv=[2,-2,2,-2,-1,1]
    outside=sum(r<F(4,5) or r>F(6,5) for r in ratios)
    plateau=sum((a>0 and r>F(6,5)) or (a<0 and r<F(4,5)) for r,a in zip(ratios,adv))
    assert (outside,plateau)==(4,2)
    answers.append({"exercise":3,"status":"passed","clip_fraction":str(F(outside,6)),"plateau_fraction":str(F(plateau,6)),"wrong_pad_scale":str(F(6,8))})
    direction=F(3,16)*F(41,150)
    assert direction==F(41,800)
    answers.append({"exercise":4,"status":"passed","direction":str(direction)})
    ref_ratio=[F(1,2)/F(1,4),F(1,2)/F(3,4)]
    assert ref_ratio==[2,F(2,3)]
    answers.append({"exercise":5,"status":"passed","wrong_reference_ratios":list(map(str,ref_ratio)),"semantic_review":"old origin fixed; detached replacement still changes measure; same graph cancels"})
    answers.append({"exercise":6,"status":"passed","semantic_review":"fixed official update checks before next step, no rollback, no post-last guarantee; mean/sample KL and surrogate limits explicitly explained"})
    old,inside,mixed=saved["results"]["points"]
    assert abs(old["loss"])<1e-12 and all(abs(a-b)<1e-12 for a,b in zip(old["loss_gradient"],[-.5,.5]))
    assert abs(inside["loss"]-(-.09975091305522395))<1e-12
    assert abs(mixed["loss"]-float(F(2,15)))<1e-12
    assert all(abs(a-b)<1e-12 for a,b in zip(mixed["loss_gradient"],[-float(F(41,150)),float(F(59,150))]))
    assert "$0.1333333$" in text and "$2/15$" in text
    assert text.count("<summary>展开详解</summary>")==6
    for item in ["labs/61-ppo-clipping/run_lab.py","labs/61-ppo-clipping/verify_saved.py","labs/61-ppo-clipping/outputs/cpu-formal-v1/report.json"]:
        assert (ROOT/item).is_file()
    result={"status":"passed","created_utc":datetime.now(timezone.utc).isoformat(),
        "chapter_sha256":sha(raw),"report_sha256":sha(REPORT.read_bytes()),
        "snippet":{"sha256":sha(snippets[0].encode()),"stdout":buffer.getvalue(),"shape":"2x4 / theta2 / scalar loss","forward_executions":1},
        "six_answers":answers,"saved_table_rows":3,"new_autograd_calls":0,"new_finite_difference_coordinates":0,
        "new_optimizer_steps":0,"new_critic_steps":0,"new_samples":0,
        "scope":"Author transfer/static checks only; fixed numerical run is unchanged. Semantic answer 6 checked against previously read official source."}
    with output.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps(result,ensure_ascii=False))

if __name__=="__main__":main()

