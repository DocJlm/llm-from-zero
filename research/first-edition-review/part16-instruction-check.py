"""Derive the two chapter tables from saved token sequences, scores and training steps."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
FOLDER=Path(__file__).resolve().parent/"part16-instruction-record"
LAB=ROOT/"labs/103-visual-evidence"
sys.path.insert(0,str(LAB))
from evidence_eval import load_materials, score_packages


def read(path):
    return json.loads(path.read_bytes())


def evidence():
    materials=load_materials()
    cases={}
    totals={}
    previous={}
    for limit in (16,64):
        folder=FOLDER/f"smol{limit}"
        package=read(folder/"predictions.json")
        scores=score_packages([package],materials)
        assert scores==read(folder/"scores.json")
        tokens=[json.loads(x) for x in (folder/"tokens.jsonl").read_bytes().splitlines()]
        assert len(tokens)==len(scores["rows"])==90
        plan=read(folder/"plan.json")
        assert plan["header"]==package["header"] and plan["header"]["execution"]["settings"]["max_new_tokens"]==limit
        totals[str(limit)]=scores["summary"]
        for token,score,ref,expected in zip(tokens,scores["rows"],materials["rows"],plan["requests"],strict=True):
            uid=ref["id"]
            assert uid==score["id"]==token["id"]==expected["id"]
            assert all(token[k]==v for k,v in score["prediction"].items())
            assert token["request_sha256"]==expected["request_sha256"] and len(token["new_ids"])<=limit
            if limit==64:
                short=previous[uid]
                length=len(short["new_ids"])
                assert short["new_ids"]==token["new_ids"][:length] and short["input_ids_sha256"]==token["input_ids_sha256"]
                if short["finish_reason"]=="eos":assert short["new_ids"]==token["new_ids"]
            else:
                previous[uid]=token
                cases[uid]=dict(id=uid,group=ref["family"]+"-"+ref["question_id"],question=ref["question"].splitlines()[-1],
                                images=ref["image_order"],gold=ref["gold"],outputs={})
            cases[uid]["outputs"][str(limit)]=dict(raw=token["raw_text"],tokens=len(token["new_ids"]),
                                                   finish=token["finish_reason"],state=score["state"],success=score["success"])
    folder=FOLDER/"choices"
    plan=read(folder/"plan.json")
    ranking=read(folder/"scores.json")
    ids={r["id"] for r in materials["rows"] if r["answer_kind"]=="boolean"}
    assert len(ids)==len(ranking)==52 and set(plan["ids"])=={r["id"] for r in ranking}==ids
    hits=dict(original=0,gray=0,always_yes=0,changed=0,total=len(ids))
    for r in ranking:
        uid=r["id"]
        case=cases[uid]
        assert r["request_sha256"]==previous[uid]["request_sha256"]
        case["choices"]={}
        for view in ("original","gray"):
            value=r[view]
            assert value["input_ids_sha256"]==previous[uid]["input_ids_sha256"]
            logps=value["per_token_logps"]
            assert set(logps)=={"yes","no","unknown"}
            for word,values in logps.items():
                assert len(values)==len(plan["candidate_suffix_ids"][word]) and all(math.isfinite(x) for x in values)
            sums={k:sum(logps[k]) for k in ("yes","no","unknown")}
            choice=max(sums,key=sums.get)
            assert choice==value["choice"]
            case["choices"][view]=dict(choice=choice,logps=sums)
            hits[view]+=int(choice==case["gold"])
        if not case["images"]:assert r["original"]==r["gray"]
        hits["always_yes"]+=int(case["gold"]=="yes")
        hits["changed"]+=int(r["original"]["choice"]!=r["gray"]["choice"])
    return dict(totals=totals,choice_summary=hits,rows=list(cases.values()))


def training():
    folder=FOLDER/"windows"
    run=read(folder/"training.json")
    plan=read(ROOT/"labs/102-multimodal-instruction/training-plan-v1.json")
    result={}
    for mode,arm in run["arms"].items():
        assert hashlib.sha256((folder/(mode+"-step10.pt")).read_bytes()).hexdigest()==arm["checkpoint_sha256"]
        assert len(arm["windows"])==20 and arm["resumed_steps"]==10
        for row,w in zip(arm["windows"],plan["windows"],strict=True):
            examples=row["microbatches"]
            assert [r["id"] for r in examples]==w["draw_order"]
            assert sum(r["tokens"] for r in examples)==row["targets"]==w["targets"][mode]
            assert sum(r["nll"] for r in examples)/row["targets"]==row["mean_nll"]
        per_split={}
        for split in ("train","dev","test"):
            ids=[k for k,r in run["before"].items() if r["split"]==split]
            tokens=sum(run["before"][k]["tokens"] for k in ids)
            assert all(arm["after"][k]["tokens"]==run["before"][k]["tokens"] for k in ids)
            per_split[split]=dict(records=len(ids),tokens=tokens,before=sum(run["before"][k]["nll"] for k in ids)/tokens,
                                  after=sum(arm["after"][k]["nll"] for k in ids)/tokens)
        result[mode]=dict(windows=arm["windows"],splits=per_split)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    result=dict(training=training(),evidence=evidence())
    dest=FOLDER/"lesson-observations.json"
    if args.write:dest.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    else:assert result==read(dest)
    for limit,totals in result["evidence"]["totals"].items():print(limit,totals["rows"],totals["states"])
