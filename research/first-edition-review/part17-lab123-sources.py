"""Cross-check identities, published input lengths, the original job matrix and byte arithmetic."""
from collections import Counter
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT, HERE, digest, read, write

LAB=ROOT/"labs/123-assistant-research"
OUT=LAB/"results"
VIEWER=ROOT/"docs/.vitepress/theme/data/assistant-research-examples.json"


def check():
    source=ROOT/"research/manifests/assistant-resource-docs-v1.json"
    d=read(VIEWER)
    r=read(OUT/"resource-design-v2/report.json")
    for item in read(source)["files"]+r["sources"]+d["sources"]:
        path=ROOT/item["path"]
        assert path.stat().st_size==item["bytes"] and digest(path)==item["sha256"]
    cfg=read(ROOT/r["sources"][0]["path"])
    lock=read(ROOT/"labs/114-multimodal-evidence/qwen-model-lock-v1.json")
    assert lock["revision"]=="895c3a49bc3fa70a340399125c650a463535e71c"
    assert digest(ROOT/r["sources"][0]["path"])==next(f["sha256"] for f in lock["metadata"] if f["name"]=="config.json")
    with TemporaryDirectory() as t:
        dest=Path(t)/"audit"
        subprocess.run([sys.executable,"-B","-X","utf8",LAB/"audit_resource_design_v1.py",
                        "--run",OUT/"resource-design-v2","--output",dest],check=True,capture_output=True)
        for name in ("report.json","proposed-shard-map.json"):
            assert (dest/name).read_bytes()==(OUT/"resource-design-audit-v1"/name).read_bytes()
    proc=read(OUT/"processor-v1/report.json")
    inputs={x["key"]:x for x in proc["records"]}
    assert len(inputs)==len(proc["records"])==60
    assert all(x["passed"] and x["model_forward_calls"]==0 for x in inputs.values())
    lengths=dict(atomic=[],adjacent=[])
    for q in d["questions"]:
        for method in lengths:
            x=inputs[q["question_id"]+"-"+method]
            shown=q["policies"][method]
            assert x["original_packet_sha256"]==shown["metric"]["packet_sha256"]
            assert shown["input_tokens"]==x["input_tokens"]
            lengths[method].append(x["input_tokens"])
    diffs=[b-a for a,b in zip(lengths["atomic"],lengths["adjacent"],strict=True)]
    text=dict(atomic=sum(lengths["atomic"]),adjacent=sum(lengths["adjacent"]),
              longer=sum(x>0 for x in diffs),shorter=sum(x<0 for x in diffs))
    assert text==dict(atomic=17851,adjacent=18692,longer=10,shorter=14)
    for key in range(1,7):
        full,part=[inputs[f"P{key:02d}-image-"+suffix] for suffix in ("full","number")]
        assert full["input_tokens"]-part["input_tokens"]==119
        for record,grid,patches,places in [(full,[1,36,26],936,234),(part,[1,6,78],468,117)]:
            mapping,=record["image_mapping"]
            assert mapping["grid_thw"]==grid and math.prod(grid)==patches
            a,b=mapping["token_interval"]
            assert b-a==places==patches//cfg["vision_config"]["spatial_merge_size"]**2
    batch=read(OUT/"batch-v2/collection/report.json")
    plan=read(LAB/"research-plan-v4/plan.json")
    assert len({x["job"]["job_id"] for x in batch["rows"]})==936
    jobs={x["job_id"]:x for x in plan["jobs"]}
    assert len(jobs)==936 and len(batch["rows"])==936
    for row,view in zip(batch["rows"],d["states"],strict=True):
        job=row["job"]
        assert jobs[job["job_id"]]==job
        for k in ("job_id","question_id","rank","repeat","profile","role","family"):
            assert job[k]==view[k]
        for k in ("state","selected_attempt","initial_saved_review_state","semantic_review","assessment","saved"):
            assert row[k]==view[k]
        for x,y in zip(row["attempts"],view["attempts"],strict=True):
            assert x["actual_launch_recorded"]==y["actual_launch_recorded"]
    assert all(g["quality_rate"] is None for g in batch["summary"]["quality_groups"])
    counts=Counter(x["state"] for x in batch["rows"])
    starts=sum(a["actual_launch_recorded"] for r in batch["rows"] for a in r["attempts"])
    assert counts==d["state_summary"] and starts==6
    h=cfg["hidden_size"]//cfg["num_attention_heads"]
    kv={str(s):2*cfg["num_hidden_layers"]*cfg["num_key_value_heads"]*h*s*4 for s in (1390,8192)}
    assert [round(v/1024**2,2) for v in kv.values()]==[76.02,448.0]
    return dict(document_inventory=digest(source),verified_document_count=len(read(source)["files"]),
                config=r["sources"][0]["sha256"],implementation=r["sources"][2]["sha256"],
                helper=digest(Path(__file__)),viewer=digest(VIEWER),resource_audit_matching=True,
                parameter_groups=r["parameter_groups"],kv_fp32_bytes=kv,processor_record_count=len(inputs),
                saved_text_lengths=text,image_pairs=6,original_jobs=len(jobs),states=counts,launches=starts,
                new_meta_constructions=0,new_forwards=0,quality_rate=None)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result=check()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["states"],result["saved_text_lengths"])
