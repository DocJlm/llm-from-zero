"""Check how the unit counted changes a report in the two shipped Python labs."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
FOUR = "first-four-labs/first-four-labs.zip"
TINY = "125-tinystories-audit/tinystories-audit-v2.zip"
LOCK = {FOUR:"84a481bad44e5aa28459c9fe8a02bd58ae4553210b928f47258566339f19c56d",
        TINY:"e3cda9fccafa11f37ad2da42e7bb1264308956746beed55cdd79aefc9a9c4d8c"}


def extract(path, folder, filename, members):
    archive = ROOT/"docs/public/labs"/path
    assert sha256(archive.read_bytes()).hexdigest()==LOCK[path]
    with ZipFile(archive) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for name in members:
            key = f"labs/{folder}/{name}"
            contents = z.read(("first-four-labs/" if path==FOUR else "")+key)
            assert contents==(ROOT/key).read_bytes()
            target = filename/key
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(contents)
    return filename/"labs"/folder


def records(tmp):
    d=extract(FOUR,"04-practice-audit",tmp,
              ["practice_tools.py","data/practice.jsonl","configs/default.json"])
    summarize=runpy.run_path(str(d/"practice_tools.py"))["summarize"]
    config=json.loads((d/"configs/default.json").read_bytes())
    assert config=={"target_rate":0.8,"input":"../data/practice.jsonl"}
    data=[json.loads(row) for row in (d/"data/practice.jsonl").read_bytes().splitlines()]
    assert [(r["correct"],r["question_count"]) for r in data]==[(8,10),(10,10),(1,5),(9,15)]
    def solve(rows):
        result=summarize(rows,config["target_rate"])
        c=sum(r["correct"] for r in rows)
        n=sum(r["question_count"] for r in rows)
        met=sum(5*r["correct"]>=4*r["question_count"] for r in rows)
        assert result==dict(record_count=len(rows),total_correct=c,total_questions=n,
                            met_count=met,accuracy=c/n if n else None)
        return dict(met=met,rows=len(rows),per_question=str(F(c,n)) if n else None,
                    per_record=str(sum(F(r["correct"],r["question_count"]) for r in rows)/len(rows)) if rows else None)
    base=solve(data)
    assert base==dict(met=2,rows=4,per_question="7/10",per_record="13/20")
    hist={}
    examples=[]
    for i,row in enumerate(data):
        counts=Counter()
        c,n=row["correct"],row["question_count"]
        for first_n in range(1,n):
            for first_c in range(first_n+1):
                if not 0<=c-first_c<=n-first_n:
                    continue
                left=dict(row,id=row["id"]+"a",correct=first_c,question_count=first_n)
                right=dict(row,id=row["id"]+"b",correct=c-first_c,question_count=n-first_n)
                now=solve(data[:i]+[left,right]+data[i+1:])
                assert now["per_question"]==base["per_question"]
                counts[now["met"]]+=1
                if (i,first_n,first_c) in [(0,5,4),(0,5,5),(3,9,9)]:
                    examples.append(dict(id=row["id"],halves=[[first_c,first_n],[c-first_c,n-first_n]],report=now))
        # Ordered splits of the number correct and the number wrong. Exclude two empty ends.
        assert sum(counts.values())==(c+1)*(n-c+1)-2
        hist[row["id"]]=dict(sorted(counts.items()))
    return dict(original=base,empty=solve([]),by_record_then_met=hist,
                ordered_splits=sum(sum(h.values()) for h in hist.values()),examples=examples)


def missing(tmp):
    d=extract(TINY,"125-tinystories-audit",tmp,["audit.py","examples-v1.json"])
    scores=runpy.run_path(str(d/"audit.py"))["score_groups"]
    cases=json.loads((d/"examples-v1.json").read_bytes())
    source=cases["grouped_scores"]
    assert [g["scores"] for g in source]==[[9,9],[3,3],[6,6]]
    masks={}
    counts=Counter()
    for keep in product([0,1],repeat=6):
        groups=[dict(g,scores=[v if keep[2*i+j] else None for j,v in enumerate(g["scores"])])
                for i,g in enumerate(source)]
        sample=scores(groups)
        sizes=[sum(keep[i:i+2]) for i in [0,2,4]]
        values=[9,3,6]
        n,m=sum(sizes),sum(x>0 for x in sizes)
        ans=F(sum(k*v for k,v in zip(sizes,values)),n) if n else None
        prompt=F(sum(v for k,v in zip(sizes,values) if k),m) if m else None
        assert [sample[k] for k in ("expected_outputs","observed_outputs","missing_outputs")]==[6,n,6-n]
        for v,k in [(ans,"observed_output_weighted_mean"),(prompt,"observed_prompt_weighted_mean")]:
            assert sample[k]==(None if v is None else {"exact":str(v),"decimal":float(v)})
        kind="undefined" if n==0 else "same" if ans==prompt else "outputs_higher" if ans>prompt else "prompts_higher"
        counts[kind]+=1
        key="".join(map(str,keep))
        masks[key]=dict(observed=n,represented_prompts=m,output_mean=str(ans) if n else None,
                        prompt_mean=str(prompt) if m else None)
        if key=="111011":
            assert groups==cases["missingness_example"]
    assert len(masks)==64
    return dict(masks=dict(sorted(counts.items())),patterns=masks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with TemporaryDirectory() as tmp:
        result=dict(code=sha256(Path(__file__).read_bytes()).hexdigest(),archives=LOCK,
                    practice=records(Path(tmp)),ratings=missing(Path(tmp)))
    content=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
    dest=Path(__file__).with_suffix(".json")
    if sys.argv[1:]==["--write"]:
        dest.write_bytes(content)
    else:
        assert not sys.argv[1:] and content==dest.read_bytes()
    print(sha256(content).hexdigest(),result["practice"],result["ratings"]["masks"])
