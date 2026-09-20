"""Generation identity, immutable stages, saved reconstruction and failure evidence."""
import copy
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import platform
import checks

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIXTURE_SHA="92535805f657ba07d05ef04a7bb82c7f48e8110b24277cd55738fafa8890c568"
DESIGN_SHA="ad8a2a6e1d932a3c6ff2577e92b7585b4caea0fb5df9786e720bc0705f6dcaae"
SOURCE_NAMES=["fixture.json","mechanisms.py","oracle.py","checks.py","protocol.py","run_lab.py"]
PROVENANCE={"design_freeze":"research/reading/grpo-course-design-freeze-v2.json",
 "fixture_design":"research/reading/grpo-course-design-fixture.json",
 "approval":"research/reading/grpo-course-root-approval.md",
 "run_plan":"research/reading/grpo-course-maintenance-run-plan-v2.json"}
LEGACY_PLAN="research/reading/grpo-course-run-plan.json"
LEGACY_PLAN_SHA="573096adada13f28145c50c0b0f3a0d9d1549327812ee482594d54704c710f7e"
LEGACY_ARCHIVED={"protocol.py","run_lab.py"}
PHASES=["input_identity","ordered_groups","counted_groups","objectives_and_gradients",
        "finite_differences","dynamic_and_length_metadata","storage_contract"]
SCOPE={"kind":"exact-finite-groups-not-training","parameters":2,"group_size":4,"ordered_groups":81,
 "count_groups":15,"fixed_points":2,"named_checks":28,"finite_difference_coordinates":4,
 "autograd_calls":0,"optimizer_steps":0,"critic_steps":0,"rollout_samples":0,"mask_metadata_loss_evaluated":False}
COUNTERS={"ordered_started":0,"ordered_completed":0,"counted_completed":0,
 "group_evaluations_started":0,"group_evaluations_completed":0,
 "fd_coordinates_started":0,"fd_coordinates_completed":0,"fd_evaluations_started":0,"fd_evaluations_completed":0}
FINAL_COUNTERS={"ordered_started":81,"ordered_completed":81,"counted_completed":15,
 "group_evaluations_started":1053,"group_evaluations_completed":1053,
 "fd_coordinates_started":4,"fd_coordinates_completed":4,"fd_evaluations_started":8,"fd_evaluations_completed":8}
AUDIT={"report_validation_calls":0,"numeric_reconstructions_started":0,"numeric_reconstructions_completed":0}

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)

def identity(path):
    p=Path(path).resolve();b=p.read_bytes()
    return {"path":p.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def identities():
    return [identity(HERE/n) for n in SOURCE_NAMES],{k:identity(ROOT/p) for k,p in PROVENANCE.items()}

def legacy_identities():
    """Only the fixed first-run inventory; archive locations are never report supplied."""
    plan_path=ROOT/LEGACY_PLAN
    if identity(plan_path)["sha256"]!=LEGACY_PLAN_SHA:raise ValueError("Known legacy run-plan bytes")
    plan=json.loads(plan_path.read_text(encoding="utf-8"))
    sources=plan["generation_sources"]
    expected_paths=[(HERE/n).relative_to(ROOT).as_posix() for n in SOURCE_NAMES]
    if [row["path"] for row in sources]!=expected_paths:raise ValueError("Legacy source inventory")
    for name,row in zip(SOURCE_NAMES,sources):
        actual=identity(HERE/"archived-source"/"cpu-formal-v1"/name if name in LEGACY_ARCHIVED else HERE/name)
        bound={"path":row["path"],"bytes":actual["bytes"],"sha256":actual["sha256"]}
        if canonical(bound)!=canonical(row):raise ValueError("Known legacy source bytes: "+name)
    provenance={k:identity(ROOT/(LEGACY_PLAN if k=="run_plan" else p)) for k,p in PROVENANCE.items()}
    if canonical(provenance["approval"])!=canonical(plan["approval"]):raise ValueError("Known legacy approval identity")
    return sources,provenance

def accepted_generation(report):
    current_sources,current_provenance=identities()
    if canonical(report["generation_sources"])==canonical(current_sources):
        if canonical(report["provenance"])!=canonical(current_provenance):raise ValueError("Current provenance inventory/identity")
        plan=json.loads((ROOT/PROVENANCE["run_plan"]).read_text(encoding="utf-8"))
        if canonical(plan["generation_sources"])!=canonical(current_sources):raise ValueError("Current source plan changed")
        return "current-source-plan"
    old_sources,old_provenance=legacy_identities()
    if canonical(report["generation_sources"])!=canonical(old_sources):raise ValueError("Generation source inventory/identity")
    if canonical(report["provenance"])!=canonical(old_provenance):raise ValueError("Legacy provenance inventory/identity")
    return "known-cpu-formal-v1-archived-source"

def fixture():
    if identity(HERE/"fixture.json")["sha256"]!=FIXTURE_SHA:raise ValueError("Fixed fixture bytes")
    if identity(ROOT/PROVENANCE["fixture_design"])["sha256"]!=FIXTURE_SHA:raise ValueError("Approved fixture bytes")
    if identity(ROOT/PROVENANCE["design_freeze"])["sha256"]!=DESIGN_SHA:raise ValueError("Approved design freeze")
    return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))

def output_directory(path):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT):raise ValueError("Output must be inside this repository")
    path.mkdir(parents=True,exist_ok=False)
    (path/"stages").mkdir()
    return path

def write_new(path,value):
    with Path(path).open("x",encoding="utf-8",newline="\n") as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")

def sanitize(value):
    if isinstance(value,float) and not math.isfinite(value):return {"nonfinite_float_evidence":repr(value)}
    if isinstance(value,dict):return {str(k):sanitize(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [sanitize(v) for v in value]
    return value

def finish_stage(output,state,name):
    index=PHASES.index(name)
    if state["completed_stages"]!=PHASES[:index]:raise ValueError("Stage order")
    state["completed_stages"].append(name);state["current_stage"]=name
    state["current_unit"]=None;state["available_partial"]=None
    path=output/"stages"/f"{index+1:02d}-{name}.json"
    write_new(path,{"schema":"grpo-stage-v1","stage":name,"state":state})
    return identity(path)

def validate_report(report):
    AUDIT["report_validation_calls"]+=1
    keys={"schema","status","generation_sources","provenance","fixture","scope","results","verification","execution"}
    if type(report)!=dict or set(report)!=keys:raise ValueError("Report schema")
    if report["schema"]!="group-relative-report-v1" or report["status"]!="numeric-complete":raise ValueError("Report version/status")
    accepted_generation(report)
    cfg=fixture()
    if canonical(report["fixture"])!=canonical(cfg):raise ValueError("Fixed fixture content")
    if canonical(report["scope"])!=canonical(SCOPE):raise ValueError("Scope/budget contract")
    ex=report["execution"]
    if set(ex)!={"started_utc","numeric_finished_utc","command","environment","counters","completed_stages","stage_snapshots"}:raise ValueError("Execution schema")
    env=ex["environment"]
    if type(env)!=dict or set(env)!={"python","device","arithmetic"}:raise ValueError("Environment schema")
    if not isinstance(env["python"],str) or not env["python"].startswith("3.12."):raise ValueError("Python 3.12")
    if env["device"]!="cpu" or env["arithmetic"]!="stdlib Fraction and binary64":raise ValueError("Runtime contract")
    checks.close(ex["counters"],FINAL_COUNTERS)
    if ex["completed_stages"]!=PHASES[:6]:raise ValueError("Numeric stage completion")
    if len(ex["stage_snapshots"])!=6:raise ValueError("Six pre-storage snapshots")
    for key in ["started_utc","numeric_finished_utc"]:
        if not isinstance(ex[key],str):raise ValueError("Time type")
        datetime.fromisoformat(ex[key])
    if datetime.fromisoformat(ex["numeric_finished_utc"])<datetime.fromisoformat(ex["started_utc"]):raise ValueError("Time order")
    if not isinstance(ex["command"],list) or not ex["command"] or not all(isinstance(x,str) for x in ex["command"]):raise ValueError("Command")
    AUDIT["numeric_reconstructions_started"]+=1
    checked=checks.numeric(report["results"],cfg)
    AUDIT["numeric_reconstructions_completed"]+=1
    checks.close(report["verification"],checked)
    return checked

def audit_snapshots(report,storage,output):
    refs=report["execution"]["stage_snapshots"]+[storage["storage_stage"]]
    for i,ref in enumerate(refs):
        path=output/"stages"/f"{i+1:02d}-{PHASES[i]}.json"
        if identity(path)!=ref:raise ValueError("Stage byte binding")
        snap=json.loads(path.read_text(encoding="utf-8"))
        if set(snap)!={"schema","stage","state"} or snap["schema"]!="grpo-stage-v1" or snap["stage"]!=PHASES[i]:raise ValueError("Stage schema")
        state=snap["state"]
        state_keys={"context","results","counters","completed_stages","current_stage","current_unit","available_partial"}
        if i==6:state_keys.add("storage_checks")
        if set(state)!=state_keys:raise ValueError("Stage state schema")
        if set(state["context"])!={"started_utc","command","generation_sources","provenance","fixture"}:raise ValueError("Stage context schema")
        checks.close(state["context"]["started_utc"],report["execution"]["started_utc"])
        checks.close(state["context"]["command"],report["execution"]["command"])
        result_keys=set()
        if i>=1:result_keys.add("ordered_groups")
        if i>=2:result_keys.add("counted_groups")
        if i>=3:result_keys.update(["evaluations","exact_means"])
        if i>=4:result_keys.add("finite_differences")
        if i>=5:result_keys.add("metadata")
        if set(state["results"])!=result_keys:raise ValueError("Completed-stage result inventory")
        counter=COUNTERS.copy()
        if i>=1:counter.update(ordered_started=81,ordered_completed=81)
        if i>=2:counter.update(counted_completed=15)
        if i>=3:counter.update(group_evaluations_started=1053,group_evaluations_completed=1053)
        if i>=4:counter.update(fd_coordinates_started=4,fd_coordinates_completed=4,fd_evaluations_started=8,fd_evaluations_completed=8)
        checks.close(state["counters"],counter)
        if i==6:checks.close(state["storage_checks"],storage["checks"])
        if state["completed_stages"]!=PHASES[:i+1] or state["current_stage"]!=PHASES[i]:raise ValueError("Stage progress")
        if state["available_partial"] is not None or state["current_unit"] is not None:raise ValueError("Completed stage partial flag")
        checks.close(state["context"]["generation_sources"],report["generation_sources"])
        checks.close(state["context"]["provenance"],report["provenance"])
        checks.close(state["context"]["fixture"],report["fixture"])
        for key,value in state["results"].items():checks.close(value,report["results"][key])
        if i>=5:
            checks.close(state["counters"],report["execution"]["counters"])
            checks.close(state["results"],report["results"])

def storage_contract(report,output,state):
    records=state["storage_checks"]
    progress=state["available_partial"]
    rejections=progress["variants"]
    state["current_unit"]=checks.LABELS[25]
    progress["checks_started"]+=1
    saved=json.loads((output/"report.json").read_text(encoding="utf-8"))
    validate_report(saved)
    records.append({"name":checks.LABELS[25],"status":"passed"})
    progress["checks_completed"]+=1
    state["current_unit"]=checks.LABELS[26]
    progress["checks_started"]+=1
    mutants=[
     ("old-probability",lambda r:r["fixture"]["model"]["old_probabilities"].__setitem__(0,"1/3")),
     ("epsilon",lambda r:r["fixture"]["statistics"].__setitem__("epsilon","1/1000")),
     ("valid-denominator",lambda r:r["results"]["evaluations"][0]["groups"][0]["weights"][0].__setitem__(0,.99)),
     ("dynamic-budget",lambda r:r["results"]["metadata"]["flow"]["budget"]["generated"].__setitem__("response_tokens",77)),
     ("gradient",lambda r:r["results"]["evaluations"][0]["gradient"].__setitem__(0,123.0)),
     ("source-inventory",lambda r:r["generation_sources"][0].__setitem__("path","other/fixture.json"))]
    for name,mutate in mutants:
        state["current_unit"]={"check":checks.LABELS[26],"variant":name}
        progress["variants_started"]+=1
        changed=copy.deepcopy(saved);mutate(changed)
        try:validate_report(changed)
        except (ValueError,AssertionError,KeyError,TypeError) as error:
            rejections.append({"name":name,"rejected":True,"exception":type(error).__name__})
            progress["variants_completed"]+=1
        else:raise AssertionError("Accepted tampered report "+name)
    records.append({"name":checks.LABELS[26],"status":"passed","variants":rejections})
    progress["checks_completed"]+=1
    state["current_unit"]=checks.LABELS[27]
    progress["checks_started"]+=1
    if identity(output/"report.json")!=identity((output/"report.json").relative_to(ROOT)):raise AssertionError("Relative/absolute identity")
    before=identity(output/"report.json")
    try:output_directory(output)
    except FileExistsError:pass
    else:raise AssertionError("Existing output accepted")
    if identity(output/"report.json")!=before:raise AssertionError("Overwrite changed original")
    records.append({"name":checks.LABELS[27],"status":"passed"})
    progress["checks_completed"]+=1
    return records
