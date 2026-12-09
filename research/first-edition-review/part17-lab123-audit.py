"""Check packet identity separately from the text projection and evaluation metrics."""
import base64
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
import json
import math
from pathlib import Path
import sys

from part17_reader_zip import ROOT, read, write, digest

run = import_module("part17-lab123-run")
extraction = import_module("part17-lab123-extract")
sys.path.insert(0,str(ROOT/run.LAB))
import track_paragraphs as trace


def rows(file):
    return list(map(json.loads,file.read_bytes().splitlines()))


def canonical(obj):
    return sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def drop(obj,*keys):
    return {k:v for k,v in obj.items() if k not in keys}


def manifest(folder):
    files = read(folder/"manifest.json")["files"]
    assert {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} == {f["path"] for f in files}|{"manifest.json"}
    assert len({f["path"] for f in files}) == len(files)
    for row in files:
        f = folder/row["path"]
        assert digest(f)==row["sha256"] and f.stat().st_size==row["bytes"]
    return {row["path"]:row["sha256"] for row in files}


def check_reader(dst):
    folder = dst/"labs/runs/my-assistant-reader-check"
    manifest(folder)
    report = read(folder/"report.json")
    assert report["passed"] and report["prepared_and_retrieval_unchanged"]
    assert report["tokenization_calls"]==report["actual_model_forward_calls"]==report["ASR_calls"]==0
    assert len(report["commands"])==5 and all(c["exit_code"]==0 for c in report["commands"])
    assert {r["policy"] for r in report["pairs"]}==set(trace.POLICIES)
    assert all(report["counts"][k]==2 for k in ["candidate","note","attempt"])
    assert not any(report["counts"].get(k) for k in ["model_run","review"])
    for item in report["pairs"]:
        name = item["policy"]
        control = folder/(name+"-control")
        writer = read(control/"report.json")
        observer = read(folder/(name+"-observe")/"report.json")
        attempt = observer["attempt"]
        assert writer["passed"] and observer["passed"] and item["writer_pid"]!=item["observer_pid"]
        assert writer["pid"]==item["writer_pid"] and observer["pid"]==item["observer_pid"]
        assert writer["note"]==observer["note"] and writer["save_receipt"]==observer["save_receipt"]
        assert observer["note"]["note"]["review_snapshot"]=={"overall":"unreviewed"}
        assert attempt["review"] is None and attempt["candidate"]["origin"]=="operator_supplied"
        assert base64.b64decode(attempt["candidate_body_base64"])==(control/"candidate.raw").read_bytes()
        assert digest(control/"candidate.raw")==item["candidate_sha256"]
        original = read(dst/run.RETRIEVAL/name/"P01-comparison/packet.json")
        assert original["packet_sha256"]==item["original_packet_sha256"]
        assert attempt["packet"]["model_input"]==original["model_input"]
        assert canonical(original["model_input"])==item["model_input_sha256"]
    return dict(pairs=report["pairs"],counts=report["counts"],processes=5,report=digest(folder/"report.json"))


def audit(root):
    receipt = read(root/"receipt.json")
    assert receipt["runner"]==digest(Path(run.__file__)) and receipt["zip"]==digest(run.ZIP)
    assert [c["exit"] for c in receipt["commands"]]==[0,0,1,0,0]
    for c in receipt["commands"]:
        assert c["log"]==digest(root/(c["name"]+".log"))
    dst = root/"extract"
    assert digest(dst/"MANIFEST.json")==receipt["manifest"]
    manifest(dst/run.LAB/"prepared-v2")
    reader = check_reader(dst)
    old, new = dst/run.RETRIEVAL, dst/"fresh-retrieval"
    a,b = manifest(old), manifest(new)
    assert a.keys()==b.keys()
    changed = {k for k in a if a[k]!=b[k]}
    receipt["different_retrieval_payloads"]=len(changed)
    raw = extraction.extract(run.ZIP)
    assert raw == trace.SOURCE.read_bytes() and digest(trace.SOURCE)==trace.LOCK
    fixture = json.loads(raw)
    packets,metrics = trace.analyze(fixture)
    runs = [read(d/"run.json") for d in (old,new)]
    assert drop(runs[0],"packets","elapsed_seconds")==drop(runs[1],"packets","elapsed_seconds")
    assert runs[1]["model_calls"]==0 and not runs[1]["references_used_for_selection"]
    acl = read(new/"acl-diagnostics.json")
    assert len(acl)==24 and all(x["private_add_remove_exact_equal"] for x in acl)
    actual = {}
    counts = Counter()
    identities = set()
    for first,second in zip(runs[0]["packets"],runs[1]["packets"],strict=True):
        ignore = ["retrieval_seconds","selection_projection_verify_seconds","packet_sha256"]
        assert drop(first,*ignore)==drop(second,*ignore)
        rel = second["path"]
        method,qid = rel.split("/")
        assert rel not in actual
        left,right = [read(d/rel/"packet.json") for d in (old,new)]
        for obj,entry in [(left,first),(right,second)]:
            assert canonical(drop(obj,"packet_sha256"))==obj["packet_sha256"]==entry["packet_sha256"]
            assert canonical(obj["model_input"])==entry["model_input_sha256"]
            identities.add(obj["packet_id"])
        assert drop(left,"packet_id","packet_sha256")==drop(right,"packet_id","packet_sha256")
        assert canonical(dict(drop(right,"packet_sha256"),packet_id=left["packet_id"]))==left["packet_sha256"]
        assert read(new/rel/"model-input.json")==right["model_input"]
        choice = read(new/rel/"selection.json")
        sim = packets[method][qid]
        assert sim["kept"]==[row["evidence_id"] for row in choice["evidence"]]
        assert choice["usage"]==dict(items=len(sim["kept"]),text_utf8=sim["bytes"])
        assert len(sim["decisions"])==6
        for step,decision in zip(sim["decisions"],choice["decisions"],strict=True):
            assert drop(step,"before","would_need")==decision
            counts[step["status"]]+=1
        actual[rel] = dict(original=first["packet_sha256"],new=second["packet_sha256"],
                           input=second["model_input_sha256"],selection=digest(new/rel/"selection.json"))
    assert len(actual)==48 and len(identities)==96
    assert changed=={rel+"/packet.json" for rel in actual}|{"run.json"}
    m,n = dst/run.MEASUREMENT,dst/"fresh-measurement"
    summaries = [read(d/"summary.json") for d in (m,n)]
    assert drop(summaries[0],"retrieval_manifest_sha256")==drop(summaries[1],"retrieval_manifest_sha256")
    for summary,source in zip(summaries,(old,new)):
        assert summary["retrieval_manifest_sha256"]==digest(source/"manifest.json")
    for x,y in zip(rows(m/"per-question.jsonl"),rows(n/"per-question.jsonl"),strict=True):
        assert drop(x,"packet_sha256")==drop(y,"packet_sha256")
        pol,key = y["policy"],y["question_id"]
        entry = actual[pol+"/"+key]
        assert entry["original"]==x["packet_sha256"] and entry["new"]==y["packet_sha256"]
        independent = metrics["all"][pol]["questions"][key]
        assert y["covered_ids"]==independent["found"] and y["all_required"]==independent["complete"]
        assert y["limitation_present"]==independent["limitation"]
        assert y["answer_correctness"] is None
    assert len(rows(n/"per-question.jsonl"))==48
    tables = []
    for item in summaries[1]["metrics"]:
        split,policy = item["split"],item["policy"]
        table = metrics[split][policy]
        assert table["complete"]==[item["all_required_count"],item["answerable"]]
        assert table["hits"]==[item["covered_paragraphs"],item["required_paragraphs"]]
        assert table["limitation"]==[item["unknown_limitation_present"],item["unanswerable"]]
        assert math.isclose(float(Fraction(table["mean_coverage"])),item["coverage_macro"],rel_tol=1e-14)
        tables.append(dict(split=split,policy=policy,**drop(table,"uses","questions")))
    assert len(tables)==6 and sum(counts.values())==288
    return dict(execution=receipt,reader=reader,retrieval=actual,decisions=dict(counts),tables=tables,
                payloads_identical=len(a)-len(changed),inputs_identical=48,
                packet_comparison="checked each digest, only packet_id and resulting SHA differ",
                original_summary=digest(m/"summary.json"),new_summary=digest(n/"summary.json"),
                projection_helper=digest(Path(extraction.__file__)),checker=digest(Path(__file__)),
                exercise=digest(Path(trace.__file__)),fixture=trace.LOCK)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = audit(Path(sys.argv[1]).resolve())
    out = Path(__file__).with_suffix(".json")
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
    if out.exists():
        assert result==read(out)
    else:
        write(out,result)
    print(result["decisions"], result["tables"][-2:])
