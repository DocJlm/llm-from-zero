"""Inspect complete authored fixtures and contracts without executing applications."""
from pathlib import Path
import ast
import base64
import copy
import hashlib
import json
import sys
from jsonschema import Draft202012Validator

ROOT = Path("labs/96-assistant-delivery")
PKG = ROOT / "src/llm_study_assistant"
APP = json.loads((PKG/"schemas/app.schema.json").read_bytes())
Draft202012Validator.check_schema(APP)
WIRE = json.loads((PKG/"schemas/vllm-wire.schema.json").read_bytes())


def validator(name, schema=APP):
    return Draft202012Validator({"$schema":schema["$schema"],"$defs":schema["$defs"],"$ref":"#/$defs/"+name})


def identity(p):
    b=p.read_bytes()
    return {"path":p.as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def unblob(value):
    raw=base64.b64decode(value["base64"],validate=True)
    assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
    return raw


cases={}
for group, count in {"core":29,"network":38,"worker":12,"state":12,"frontend":21,"product":8}.items():
    idx=json.loads((ROOT/"fixtures"/(group+"-index.json")).read_bytes())
    assert idx["case_count"]==len(idx["cases"])==count
    loaded=[]
    for row in idx["cases"]:
        p=ROOT/"fixtures"/row["path"]; actual=identity(p)
        assert actual["bytes"]==row["bytes"] and actual["sha256"]==row["sha256"]
        data=json.loads(p.read_bytes()); assert data["case_id"]==row["case_id"]
        assert "not_executed" in data["status"]
        loaded.append(data)
    assert len({c["case_id"] for c in loaded})==count
    cases[group]=loaded

network_entities=0
for case in cases["network"]:
    validator("AskRequest").validate(case["application_request"])
    validator("TaskCreate").validate(case["setup"]["task_request"])
    for key in ["corpus_path","policy_path","config_path","profile_template_path"]:
        assert (ROOT/"fixtures/network"/case["setup"][key]).resolve().is_file()
    for exchange in case["exchanges"]:
        assert exchange["expected_path"] in {"/tokenize","/v1/chat/completions"}
        response=exchange["response"]
        if response.get("mode")=="hold_after_full_request":
            assert response["max_hold_ms"]==5000
            continue
        if "wire_file" in response:
            p=ROOT/"fixtures"/response["wire_file"]; raw=p.read_bytes()
            assert len(raw)==response["wire_bytes"] and hashlib.sha256(raw).hexdigest()==response["wire_sha256"]
            entity=raw[response["entity_offset"]:]
            assert len(entity)==response["entity_bytes"] and hashlib.sha256(entity).hexdigest()==response["entity_sha256"]
            continue
        original=unblob(response["entity_original"]); sent=unblob(response["entity_sent"]); wire=unblob(response["wire"])
        assert b"".join(unblob(x) for x in response["socket_writes"])==wire
        head,transport=wire.split(b"\r\n\r\n",1)
        expected_head=f'HTTP/1.1 {response["status"]} '.encode()
        assert head.startswith(expected_head)
        headers=[line.decode("ascii").split(": ",1) for line in head.split(b"\r\n")[1:]]
        assert headers==response["headers"]
        if response["framing"]!="chunked": assert transport==sent
        if case["expected"]["draft_present"]:
            parsed=json.loads(original.decode("utf-8"))
            validator("TokenizeResponse" if exchange["role"]=="tokenize" else "ChatResponse",WIRE).validate(parsed)
        network_entities+=1
    assert case["expected"]["model_calls"]==0 and case["expected"]["automatic_retries"]==0
assert next(x for x in cases["network"] if x["case_id"]=="N35")["controls"]["accepted_body_bytes_at_most"]==1048576

for case in cases["worker"]:
    assert case["controlled_child"].startswith("test-only")
    for frame in case["frames"]:
        assert frame["version"]==1
        if frame["type"]=="body": base64.b64decode(frame["base64"],validate=True)
    if "raw_stdout" in case["control"]: unblob(case["control"]["raw_stdout"])
assert next(x for x in cases["worker"] if x["case_id"]=="W04")["frames"][0]["pid"]=="{{OWNED_PID_PLUS_ONE}}"

for case in cases["state"]:
    assert case["fault"]["never_exposed_to_user_request"] is True
    assert case["not_a_power_loss_or_disk_hardware_test"] is True
    assert len({x["name"] for x in case["setup"]})==len(case["setup"])
    for item in case["setup"]:
        name={"create_task":"TaskCreate","ask_wait":"AskRequest"}.get(item["action"])
        if name: validator(name).validate(item["input"])
        if item["action"]=="configure_stub_profile":
            p=(ROOT/"fixtures/state"/item["profile_template"]).resolve()
            validator("GenerationProfile").validate(json.loads(p.read_bytes()))
    op=case["target_operation"]
    if op["action"]=="ask_wait": validator("AskRequest").validate(op["input"])
    if op["action"]=="save_note":
        inp=copy.deepcopy(op["input"]); assert inp["draft_id"]=={"$from":"ask.draft.draft_id"}
        assert any(x["name"]=="ask" for x in case["setup"])
        inp["draft_id"]="shape-draft"; validator("SaveRequest").validate(inp)
    assert case["model_calls_expected"]==0

for case in cases["frontend"]:
    raw=unblob(case["raw_template"])
    assert b"\r\n\r\n" in raw and b"{{AUTHORITY}}" in raw or case["case_id"]=="F04"
    assert case["expected_tasks_created"]==(1 if case["expected_http_status"]==201 else 0)
for case in cases["product"]:
    assert case["actions"] and case["expected"] and case["evidence_required"]

model=json.loads((ROOT/"model-design.json").read_bytes())
assert model["status"]=="design_only_not_executed" and model["calls_executed"]==0
assert len(model["profiles"])==4 and len(model["cases"])==8
assert len(set(model["run_ids"]))==len(model["run_ids"])==32
assert model["planned_generation_requests"]==sum(c["expected_generation_requests"] for c in model["cases"])*4==24
for case in model["cases"]:
    for doc in case["imports"]: validator("DocumentInput").validate(doc)
    assert case["semantic_expectations_are_not_passed_to_model"] is True
old=json.loads(Path("labs/95-trust-boundaries/generation-design.json").read_bytes())
assert model["model"]=={k:old["model"][k] for k in ["id","revision"]}
assert model["weight_expected"]=={k:old["weight_identity_from_previous_manifest"][k] for k in ["filename","bytes","sha256"]}
assert model["multi_gpu"]["tensor_parallel_claim"] is False

# Only authored shape controls: do not claim these as database or browser observations.
status={"schema_version":"lab96.v1","kind":"runtime_status","app_version":"0.1.0","actor_id":"local-reader",
        "code_manifest_sha256":"a"*64,"config_sha256":"b"*64,"frontend_binding":{"host":"127.0.0.1","port":8765},
        "index_sha256":"c"*64,"policy_revision":1,"active_attempt_id":None,"queued_count":0,
        "capabilities":{"extract":True,"generate_configured":False,"replay_cli":True,"read_only":True}}
validator("RuntimeStatus").validate(status)
doctor={"schema_version":"lab96.v1","kind":"doctor_report","status":"failed","package_manifest_sha256":None,
        "config_sha256":None,"workspace_present":False,"checks":[{"name":"manifest","status":"failed","code":"package_integrity"}],"model_contacted":False}
validator("DoctorReport").validate(doctor)
for name,kind in [("TaskPage","task_page"),("AttemptPage","attempt_page"),("NotePage","note_page")]:
    validator(name).validate({"schema_version":"lab96.v1","kind":kind,"items":[],"next_cursor":None})

for fn in ["research/prepare-application-delivery-core.py","research/prepare-application-delivery-core-cases.py",
           "research/prepare-application-delivery-network-inputs.py","research/prepare-application-delivery-system-inputs.py",
           "research/check-application-delivery-core-inputs.py",__file__]:
    ast.parse(Path(fn).read_text(encoding="utf-8"))
assert not (PKG/"__init__.py").exists()
assert not (ROOT/"input-freeze.json").exists()
report={
    "date":"2026-10-06","status":"pass","scope":"Authored inputs/provenance/shape consistency, not execution of the120 cases.",
    "case_groups":{k:len(v) for k,v in cases.items()},"authored_total":sum(len(v) for v in cases.values()),
    "cases_executed":0,"network_entity_blobs_identity_checked":network_entities,
    "network_sockets_opened":0,"worker_processes_launched":0,"sqlite_faults_run":0,"browser_actions":0,
    "model_profile_cases_designed":32,"planned_generation_requests":24,"model_calls":0,
    "runtime_status_doctor_and_page_shape_controls":"passed",
    "metadata_or_input_not_execution":True,"independent_review":False,
    "files":[identity(p) for p in sorted(ROOT.rglob("*")) if p.is_file()],
}
out=Path(sys.argv[sys.argv.index("--out")+1]) if "--out" in sys.argv else Path("research/application-delivery-system-input-validation.json")
assert not out.exists()
out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
print(json.dumps({k:v for k,v in report.items() if k!="files"},ensure_ascii=False,indent=2))
