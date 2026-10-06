"""Static author-input audit only. No controller, worker, model or disk DB."""
import hashlib
import json
import math
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from importlib.metadata import version
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/94-task-state"
def load(name):
    return json.loads((LAB / name).read_bytes())
def sha(b):
    return hashlib.sha256(b).hexdigest()
def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
schemas = load("schemas.json")
Draft202012Validator.check_schema(schemas)
def valid(name, x):
    Draft202012Validator({**schemas,"$ref":"#/$defs/"+name},format_checker=FormatChecker()).validate(x)
scenarios, expected = load("scenarios.json"), load("expectations.json")
tasks = {t["task_id"]:t for t in load("tasks.json")}
sources = {d["evidence_id"]:d for d in load("corpus.json")["documents"]}
checks = []
def record(name, detail):
    checks.append({"name":name,"status":"passed","detail":detail})

for filename,definition in schemas["file_definitions"].items():
    valid(definition,load(filename))
record("all-declared-json-file-shapes",len(schemas["file_definitions"]))

for filename, definition in [
    ("tasks.json","task"),("actors.json","actor"),("memories.json","memory"),
    ("scenarios.json","scenario"),("expectations.json","expectation"),
    ("contexts.json","context"),("negative-cases.json","negative_case"),
    ("raw-manifest.json","identity")]:
    rows = load(filename)
    for r in rows:
        valid(definition,r)
    record("schema:"+filename,len(rows))
valid("config",load("config.json"))
for d in sources.values():
    valid("source",d)
    assert sha(d["text"].encode("utf-8"))==d["text_sha256"]
record("schemas-and-source-hashes",len(schemas["$defs"]))
assert (LAB/"answer.schema.json").read_bytes()==(ROOT/"labs/93-agent-control/answer.schema.json").read_bytes()
assert schemas["$defs"]["answer"]==load("answer.schema.json")
origin=load("source-bindings.json")["source_file"]
old=(ROOT/origin["path"]).read_bytes()
assert len(old)==origin["bytes"] and sha(old)==origin["sha256"]
old_docs=json.loads(old)["documents"]
for d in sources.values():
    idx=int(d["source_pointer"].split("/")[-1])
    assert {k:v for k,v in d.items() if k!="evidence_id"}==old_docs[idx]
record("prior-source-identity-and-unmodified-projection",5)

assert len(scenarios)==len(expected)==52
ids=[s["id"] for s in scenarios]
assert len(set(ids))==len(ids) and ids==[e["id"] for e in expected]==[r["id"] for r in load("manual-reviews.json")]
raw_names={}
for f in load("raw-manifest.json"):
    b=(LAB/f["path"]).read_bytes()
    assert len(b)==f["bytes"] and sha(b)==f["sha256"]
    raw_names[f["path"]]=b
for s,e in zip(scenarios,expected):
    assert all(p in raw_names for p in s["raw_sequence"])
    assert e["controlled_exit_codes"]==[73]*len(s["exits"])
    assert len(s["exits"])+1+s["terminal_reopens"]+int(s["concurrent_stale_writer"])<=4
    assert e["durable_counters"]["model_requests_started"]==0
    assert e["durable_counters"]["observations_accepted"]<=1
    assert e["durable_counters"]["validation_commits"]<=1
    assert e["primary_owner_task_artifacts"]<=e["committed_artifacts_total"]
matrix=load("check-matrix.json")
covered={v for cases in matrix["crash_boundaries"].values() for v in cases}
covered.update(v for cases in matrix["families"].values() for v in cases)
assert covered==set(ids)
assert all(matrix["crash_boundaries"].values())
record("matrix-coverage-and-explicit-bounds",{"scenarios":52,"crash_boundaries":10,"raw_files":len(raw_names)})

class Rejected(ValueError):
    pass
def reject(stage):
    raise Rejected(stage)
def pairs(items):
    d={}
    for k,v in items:
        if k in d:
            reject("duplicate_key")
        d[k]=v
    return d
def finite(x):
    if isinstance(x,float) and not math.isfinite(x): reject("non_finite")
    if isinstance(x,dict):
        for v in x.values():finite(v)
    elif isinstance(x,list):
        for v in x:finite(v)
def depth(x):
    if isinstance(x,dict):return 1+max((depth(v) for v in x.values()),default=0)
    if isinstance(x,list):return 1+max((depth(v) for v in x),default=0)
    return 0
def parse(b,target):
    if target=="proposal" and len(b)>8192:reject("byte_limit")
    try:t=b.decode("utf-8")
    except UnicodeError:reject("utf8")
    try:x=json.loads(t,object_pairs_hook=pairs,parse_constant=lambda _:reject("non_finite"))
    except Rejected:raise
    except ValueError:reject("json")
    finite(x)
    if depth(x)>16:reject("depth")
    return x
def check_target(target,x,task="TS01"):
    name={"proposal":"proposal","memories":"memory","corpus":"source","scenarios":"scenario","config":"config"}[target]
    rows=x["documents"] if target=="corpus" else x if target in ["memories","scenarios"] else [x]
    try:
        for r in rows:valid(name,r)
        if target=="memories":
            for r in rows:
                datetime.fromisoformat(r["observed_at"].replace("Z","+00:00"))
        if target=="config":
            datetime.fromisoformat(x["evaluation_time"].replace("Z","+00:00"))
    except Exception:reject("schema")
    if target=="proposal":
        t=tasks[task]
        if any(x[k]!=t[k] for k in ["task_id","task_revision","source_scope_id"]):reject("binding")
        if x["kind"]=="save_card":
            for c in x["answer"]["claims"]:
                for cite in c["citations"]:
                    eid=cite["evidence_id"]
                    if eid not in t["allowed_evidence_ids"] or "learner" not in sources[eid]["allow_groups"]:reject("scope")
                    text,quote=sources[eid]["text"],cite["quote"]
                    hits=sum(text.startswith(quote,i) for i in range(len(text)))
                    if hits<cite["occurrence"]:reject("quote")
    if target in ["memories","corpus"]:
        for r in rows:
            if sha(r["text"].encode("utf-8"))!=r["text_sha256"]:reject("hash")
        key="memory_id" if target=="memories" else "doc_id"
        if len({r[key] for r in rows})!=len(rows):reject("unique")
        if target=="memories":
            for r in rows:
                vals=[r[k] is None for k in ["source_doc_id","source_revision","source_text_sha256"]]
                if any(vals) and not all(vals):reject("source_tuple")
    if target=="scenarios":
        for r in rows:
            for path in r["raw_sequence"]:
                full=(LAB/path).resolve()
                if not full.is_relative_to(LAB.resolve()) or path not in raw_names:reject("path")

negative_results=[]
for f in load("negative-cases.json"):
    try:
        x=parse((LAB/f["path"]).read_bytes(),f["target"])
        check_target(f["target"],x)
        raise AssertionError("Negative unexpectedly accepted: "+f["id"])
    except Rejected as e:
        assert str(e)==f["expected_stage"],(f["id"],str(e),f["expected_stage"])
        negative_results.append({"id":f["id"],"actual_stage":str(e)})
record("negative-static-checks",negative_results)
for task in tasks:
    for kind in ["save","final"]:
        check_target("proposal",parse((LAB/f"raw/{task}-{kind}.bin").read_bytes(),"proposal"),task)
for s in scenarios:
    if s["id"] in ["J01","J02","J03"]:continue
    for p in s["raw_sequence"]:
        check_target("proposal",parse((LAB/p).read_bytes(),"proposal"),s["task_id"])
record("valid-authored-raw-mechanical-checks","All normal raw sequences; J01/J02/J03 deliberately fail inside scenarios.")

for r in load("request-identities.json"):
    valid("request",r["request"])
    assert sha(canonical(r["request"]))==r["request_sha256"]
    assert r["candidate_artifact_id"].startswith("card-"+r["request_sha256"])
record("candidate-request-identities",len(load("request-identities.json")))

# Only parse the declared DDL in memory and inspect FK presence. No task rows,
# controller, process failure or persistence experiment is performed here.
ddl_records=[]
for name in ["state.sql","tool.sql","model-ledger.sql"]:
    conn=sqlite3.connect(":memory:",autocommit=True)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript((LAB/name).read_text(encoding="utf-8"))
    tables=[r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    ddl_records.append({"ddl":name,"tables":tables,"foreign_keys":conn.execute("PRAGMA foreign_keys").fetchone()[0]})
    conn.close()
record("ddl-syntax-in-memory-only",ddl_records)
g=load("generation-design.json")
assert len(g["runs"])==18 and len({r["run_id"] for r in g["runs"]})==18
assert {(r["task_id"],r["condition"],r["interruption"],r["seed"]) for r in g["runs"]}=={
    (t,c,i,0) for t in tasks for c in ["full_history","lossy_summary","structured_state"]
    for i in ["none","after_tool_commit_once"]}
assert g["token_contract"]["input_cap"]+g["token_contract"]["per_request_max_new_tokens"]==g["token_contract"]["operating_window"]
record("generation-design-matrix","18 planned runs; no model/tokenizer files loaded or measured.")
report={"status":"static_input_checks_passed_not_runtime_acceptance","date":datetime.now(timezone.utc).isoformat(),
        "python":sys.version.split()[0],"jsonschema":version("jsonschema"),"sqlite":sqlite3.sqlite_version,
        "checks":checks,"checker_sha256":sha(Path(__file__).read_bytes()),
        "controller_implemented":False,"workers_launched":0,"model_requests":0}
if not (LAB/"input-freeze.json").exists():
    (ROOT/"research/application-task-state-input-static.json").write_bytes(
        (json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
else:
    frozen=load("input-freeze.json")
    for f in frozen["files"]:
        b=(LAB/f["path"]).read_bytes()
        assert len(b)==f["bytes"] and sha(b)==f["sha256"],f["path"]
    assert sha(canonical(frozen["files"]))==frozen["manifest_sha256"]
    # Preserve the historical pre-implementation report and its identity.
    print(json.dumps({"frozen_inputs_verified":len(frozen["files"]),"historical_report_overwritten":False}))
print(json.dumps({"status":report["status"],"check_groups":len(checks),"negative_cases":len(negative_results),"scenarios":len(scenarios)}))
