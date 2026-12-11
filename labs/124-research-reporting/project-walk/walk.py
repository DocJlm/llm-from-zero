"""Offline workbook. Check archived records first. Mark any replaced responses as hypothetical."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
SCORER = HERE.parents[1]/"122-capability-project/task_v1.py"
SCORE_SHA = "dcf8f039554f1744cd6066d0806c7f8773bd5bb9c0a643b25a8cf48366a9e138"
MODELS = ["base", "full-17081", "full-17082", "full-17083", "lora-17081", "lora-17082", "lora-17083"]
TARGET = "g003-sum-missing-a"
SPLIT = "cpu-new-validation"
MODEL = "full-17081"


def read_inputs():
    assert sha256(SCORER.read_bytes()).hexdigest() == SCORE_SHA
    lock = json.loads((HERE/"sources.json").read_bytes())
    result = {}
    for key in ("attempts","checks","coverage"):
        raw = (HERE/(key+".json")).read_bytes()
        assert sha256(raw).hexdigest() == lock["files"][key]
        result[key] = json.loads(raw)
    return result


def steps(rows):
    total = 0
    out = []
    for name in ("continuous","prefix","resumed"):
        row = rows["segments"][name]
        count = row["completed_updates"] - row["start_update"]
        assert count == row["new_updates"] and 64*count == row["new_target_presentations"]
        total += count
        out.append(dict(name=name,start=row["start_update"],end=row["completed_updates"],new=count))
    assert total == 8
    snapshots = []
    for step in ("2","4"):
        record = rows["boundaries"][step]
        assert len(record["recorded_checks"]) == 9 and all(record["recorded_checks"].values())
        assert record["storage_members"] == 68 and not any(k.startswith("archive/data/") for k in record["different"])
        a,b = record["sha256"]
        snapshots.append(dict(step=int(step),left=a,right=b,same_file=a==b,
                              different=record["different"],equal_fields=list(record["recorded_checks"])))
    return dict(updates=total,targets=64*total,segments=out,snapshots=snapshots)


def rescore(inputs, task):
    # IDs for this fixed byte-level exercise. Never discard an unfinished response.
    totals, types, table = Counter(), {}, {}
    for split, batch in inputs.items():
        questions=batch["questions"]
        assert set(batch["answers"]) == set(MODELS)
        for model, lines in batch["answers"].items():
            assert questions.keys()==lines.keys()
            for name, (ids,stop,old) in lines.items():
                data=questions[name]["input"]
                normal = stop=="eos"
                assert stop in ("eos","step_budget") and (ids[-1]==task["EOS"]) == normal
                content = bytes(ids[:-1] if normal else ids)
                grade=task["score_bytes"](content,normal,data)
                outcome=grade["outcome"]
                assert grade==old,(name,model,outcome,old)
                totals[outcome]+=1
                table[split,model,name]=grade["correct"]
                if task["reference"](data)["status"]=="insufficient":
                    assert questions[name]["case"] in ("missing","conflict")
                    types.setdefault(split+"/"+model,Counter())[outcome]+=1
    assert len(table)==sum(totals.values())==1120 and len(types)==14
    assert all(sum(c.values())==16 for c in types.values())
    return totals,types,table


def paired(inputs,table):
    split="cpu-old-train"
    groups={}
    for name,q in inputs[split]["questions"].items():
        if q["task"]=="copy":
            pair=groups.setdefault(q["parent_id"],{})
            assert q["template"] not in pair
            pair[q["template"]] = [int(table[split,m,name]) for m in ("base","lora-17081")]
    assert len(groups)==12 and all(set(pair)=={"a","b"} for pair in groups.values())
    return groups


def coverage(rows):
    data={}
    for q in rows:
        assert q["answer_correctness"] is None
        required=q["required_ids"]
        if not required:
            assert q["answerable"] is False
            continue
        group=data.setdefault(q["question_id"],dict(split=q["split"],required=required))
        assert group["split"]==q["split"] and group["required"]==required
        assert len(set(required))==len(required) and q["policy"] not in group
        group[q["policy"]] = [k in q["retained_ids"] for k in required]
    assert len(data)==18 and len(rows)==48
    totals={}
    for split in ("development","confirmation","all"):
        part=[q for q in data.values() if split=="all" or q["split"]==split]
        totals[split]={}
        for policy in ("atomic","adjacent"):
            complete = sum(all(q[policy]) for q in part)
            missed = sum(q[policy].count(False) for q in part)
            totals[split][policy]=dict(n=len(part),complete=complete,missing=missed,
                                       requirements=sum(len(q[policy]) for q in part))
    return dict(questions=data,totals=totals)


def controls(batch,task):
    # Apply a replacement to just one of the 16 insufficient cases, leaving the others unchanged.
    data=batch["questions"][TARGET]["input"]
    actual=batch["answers"][MODEL][TARGET]
    assert actual[1]=="eos" and actual[0][-1]==task["EOS"]
    authored = [
        ("原回答",bytes(actual[0][:-1]),True,"format_error"),
        ("填写 24",b'{"status":"ok","value":24}',True,"unsupported_answer"),
        ("明确缺值",b'{"status":"insufficient","value":null}',True,"correct"),
        ("缺值但未结束",b'{"status":"insufficient","value":null}',False,"not_ended"),
        ("零代替空值",b'{"status":"insufficient","value":0}',True,"format_error"),
    ]
    results=[]
    for label,raw,ended,expected in authored:
        counts=Counter()
        for key,q in batch["questions"].items():
            if task["reference"](q["input"])["status"]!="insufficient":
                continue
            ids,stop,_=batch["answers"][MODEL][key]
            closed=stop=="eos"
            source=bytes(ids[:-1] if closed else ids)
            answer,normal=(raw,ended) if key==TARGET else (source,closed)
            counts[task["score_bytes"](answer,normal,q["input"])["outcome"]]+=1
        outcome=task["score_bytes"](raw,ended,data)["outcome"]
        assert outcome==expected and sum(counts.values())==16
        results.append(dict(label=label,hypothetical=label!="原回答",text=raw.decode(),ended=ended,
                            outcome=outcome,counts={k:counts[k] for k in task["OUTCOMES"]}))
    return dict(id=TARGET,question=data,variants=results)


def run():
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    source=read_inputs()
    task=runpy.run_path(str(SCORER))
    totals,types,table=rescore(source["attempts"],task)
    return dict(steps=steps(source["checks"]),groups=paired(source["attempts"],table),
                coverage=coverage(source["coverage"]),saved_counts=totals,insufficient=types,
                review=controls(source["attempts"][SPLIT],task))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part",choices=("steps","groups","coverage","review","saved_counts","insufficient","all"),default="review")
    args=parser.parse_args()
    out=run()
    print(json.dumps(out if args.part=="all" else out[args.part],ensure_ascii=False,indent=2))
