"""Reduce existing project materials to the fields used in the offline workbook, retaining source hashes."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest

CODE=ROOT/"labs/124-research-reporting/project-walk"
TASK=ROOT/"labs/122-capability-project/task_v1.py"
SCRIPT=CODE/"walk.py"
DATA=ROOT/"docs/.vitepress/theme/data/project-walk.json"
RECORD=HERE/"project-walk-replay.json"


def extract():
    sources=read(HERE/"project-sources.json")
    checked={}
    def take(archive,member):
        spec=sources["archives"][archive]
        path=ROOT/"docs/public"/spec["path"]
        if archive not in checked:
            assert digest(path)==spec["sha256"]
            checked[archive]=dict(**spec,members={})
        with ZipFile(path) as z:
            raw=z.read(member)
        checked[archive]["members"][member]=sha256(raw).hexdigest()
        return raw

    lab="labs/122-capability-project/"
    def records(f):
        raw=take("capability-project-v2",lab+"results/"+f)
        assert raw==(ROOT/lab/"results"/f).read_bytes()
        rows=list(map(json.loads,raw.splitlines()))
        assert len(rows)==len({r["id"] for r in rows})
        return {r["id"]:r for r in rows}

    assert take("capability-project-v2",lab+"task_v1.py")==TASK.read_bytes()
    attempts={}
    for split in ("cpu-new-validation","cpu-new-confirmation","cpu-old-train","cpu-old-validation","cpu-old-confirmation"):
        q=records("data-stage-v1/prepared/"+split+".jsonl")
        answers={}
        for model in ("base","full-17081","full-17082","full-17083","lora-17081","lora-17082","lora-17083"):
            rows=records("generation-stage-v1/scored/"+model+"/"+split+".jsonl")
            assert rows.keys()==q.keys()
            answers[model]={}
            for key,r in rows.items():
                assert all(q[key][k]==r[k] for k in ("task","case","split","parent_id"))
                end=r["stop_reason"]=="eos"
                assert end==r["normal_end"] and not r["illegal_protocol_ids"]
                ids=r["sampled_ids"]
                assert len(ids)==r["generated_steps"]
                assert r["answer_token_ids"]==(ids[:-1] if end else ids)
                assert bytes(r["answer_token_ids"]).hex()==r["raw_hex"]
                answers[model][key]=[ids,r["stop_reason"],r["score"]]
        attempts[split]=dict(questions={k:{j:r[j] for j in ("input","task","case","parent_id","template")} for k,r in q.items()},
                             answers=answers)
    prior=sources["windows"]["boundaries"]
    base="cpu-pair/labs/121-small-lm-project/results/ddp-cpu-v2/"
    segments={}
    for name in ("continuous","prefix","resumed"):
        raw=json.loads(take("cpu-pair",base+name+"/run.json"))
        profile=raw["identity"]["profile"]
        assert profile["world_size"]*profile["micro_batch_per_rank"]*profile["accumulation"]*profile["context"]==64
        segments[name]={k:raw[k] for k in ("completed_updates","start_update","new_updates","new_target_presentations")}
    states=read(HERE/"project-states.json")
    for row,c in zip(json.loads(take("cpu-pair",base+"boundaries.json")),states["comparisons"],strict=True):
        v=prior[str(row["step"])]
        assert [row["continuous_sha256"],row["other_sha256"]]==c["sha256"]==v["sha256"]
        assert row["equal"]==v["recorded_checks"] and set(c["states"])==set(row["equal"])
    qname="labs/123-assistant-research/results/evidence-measurement-v1/per-question.jsonl"
    raw=take("assistant-research-v1",qname)
    assert raw==take("research-reporting-v2","labs/124-research-reporting/evidence-v1/questions.jsonl")
    keys=("question_id","policy","split","required_ids","retained_ids","answer_correctness","answerable")
    rows=[{k:r[k] for k in keys} for r in map(json.loads,raw.splitlines())]
    files={}
    for key,obj in [("attempts",attempts),("coverage",rows),("checks",dict(segments=segments,boundaries=prior))]:
        f=CODE/(key+".json")
        if key=="attempts":
            f.write_bytes((json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n").encode())
        else:
            write(f,obj)
        files[key]=digest(f)
    lock=dict(files=files,archives=checked,state_reports={n:digest(HERE/n) for n in ("project-sources.json","project-states.json")})
    write(CODE/"sources.json",lock)
    out=json.loads(subprocess.check_output([sys.executable,"-I","-S","-B","-X","utf8",SCRIPT,"--part","all"]))
    assert sum(out["saved_counts"].values())==1120
    assert out["review"]["variants"][0]["counts"]["format_error"]==11
    write(DATA,{k:out[k] for k in ("steps","groups","coverage","review")})
    write(RECORD,dict(program=digest(SCRIPT),extractor=digest(Path(__file__)),sources=digest(CODE/"sources.json"),
                      view=digest(DATA),python=sys.version.split()[0],results=out))
    print(files,out["saved_counts"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    extract()
