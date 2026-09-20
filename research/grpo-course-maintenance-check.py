"""Bounded N1/N2 maintenance audit; one legacy reconstruction and one storage stub."""
from datetime import datetime,timezone
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/62-group-relative-objectives"
OUT=ROOT/"research/reading/grpo-course-maintenance-check.json"
OLD_FREEZE=ROOT/"research/reading/grpo-course-numerical-freeze.json"
OLD_FREEZE_SHA="f6639cba25b7aedc828cb3548781039bd53639ca232cee4d3d2ab3a6a37f743d"
ARCHIVES={
 "protocol.py":(10712,"63a433f56c312b8970604211ff4981680d18d9405fc0ce2c7fcf47ad3adc6e35"),
 "run_lab.py":(4636,"1a3c2565bd163241d2dff8bb0e700a2267ae4e64148d1d51b5c22818426fb073"),
 "verify_saved.py":(2862,"8097914015a13e5653f65e4da1c7bb1230f3ecf862bad9307499a34273e2f5a5")}

def identity(path):
    b=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def need(value,label):
    if not value:raise ValueError(label)

def identity_audit():
    need(identity(OLD_FREEZE)["sha256"]==OLD_FREEZE_SHA,"Fixed historical freeze")
    frozen=json.loads(OLD_FREEZE.read_text(encoding="utf-8"));mappings=[]
    expected_old_paths={(LAB/name).relative_to(ROOT).as_posix():name for name in ARCHIVES}
    for row in frozen["products"]+frozen["dependencies"]:
        path=ROOT/row["path"]
        if row["path"] in expected_old_paths:
            name=expected_old_paths[row["path"]];n,h=ARCHIVES[name]
            need((row["bytes"],row["sha256"])==(n,h),"Exact original freeze row")
            actual=identity(LAB/"archived-source/cpu-formal-v1"/name)
            need((actual["bytes"],actual["sha256"])==(n,h),"Exact archive bytes")
            mappings.append({"historical":row,"archive":actual,"current":identity(path)})
        else:need(identity(path)==row,"Unchanged historical item "+row["path"])
    need(len(mappings)==3,"Exactly three archived old products")
    plan_path=ROOT/"research/reading/grpo-course-maintenance-run-plan.json"
    plan=json.loads(plan_path.read_text(encoding="utf-8"))
    for row in plan["generation_sources"]:need(identity(ROOT/row["path"])==row,"New source plan")
    for name in ["mechanisms.py","oracle.py","checks.py","protocol.py","run_lab.py","verify_saved.py"]:
        ast.parse((LAB/name).read_text(encoding="utf-8"))
    for name in ["run_lab.py","verify_saved.py"]:
        tree=ast.parse((LAB/name).read_text(encoding="utf-8"))
        guard=tree.body[1]
        need(isinstance(guard,ast.If) and ast.dump(guard.test)==ast.dump(ast.UnaryOp(op=ast.Not(),operand=ast.Name(id="__debug__",ctx=ast.Load()))),"Guard before imports")
    return {"status":"passed","old_freeze":identity(OLD_FREEZE),"products":len(frozen["products"]),
        "dependencies":len(frozen["dependencies"]),"archive_mappings":mappings,
        "current_run_plan":identity(plan_path),"old_in_place_verifier_not_claimed_valid":True}

def run_command(args):
    env=dict(os.environ);env.pop("PYTHONOPTIMIZE",None)
    p=subprocess.run([sys.executable,"-B",*args],cwd=ROOT,env=env,capture_output=True,text=True,encoding="utf-8")
    return {"command":[sys.executable,"-B",*args],"returncode":p.returncode,"stdout":p.stdout,"stderr":p.stderr}

def storage_stub():
    sys.path.insert(0,str(LAB))
    import protocol
    output=LAB/"outputs/cpu-formal-v1"
    report=json.loads((output/"report.json").read_text(encoding="utf-8"))
    state={"storage_checks":[],"current_stage":"storage_contract","current_unit":None,
           "available_partial":{"kind":"storage-contract","variants":[],"checks_started":0,
                                "checks_completed":0,"variants_started":0,"variants_completed":0}}
    calls=[];original=protocol.validate_report
    def stub(changed):
        calls.append(len(calls)+1)
        if len(calls)==1:return {}
        if len(calls) in (2,3):raise ValueError("controlled earlier variant rejection")
        raise RuntimeError("controlled later storage failure")
    protocol.validate_report=stub
    failure=None
    try:protocol.storage_contract(report,output,state)
    except RuntimeError as error:failure={"type":type(error).__name__,"message":str(error)}
    finally:protocol.validate_report=original
    need(failure=={"type":"RuntimeError","message":"controlled later storage failure"},"Intended failure reached")
    need(calls==[1,2,3,4],"Exactly four stub calls")
    need(state["storage_checks"]==[{"name":protocol.checks.LABELS[25],"status":"passed"}],"Completed positive stays in driver state")
    partial=state["available_partial"]
    need([r["name"] for r in partial["variants"]]==["old-probability","epsilon"],"Two completed rejections retained")
    need(partial["checks_started"]==2 and partial["checks_completed"]==1,"Actual check progress")
    need(partial["variants_started"]==3 and partial["variants_completed"]==2,"Actual variant progress")
    need(state["current_unit"]=={"check":protocol.checks.LABELS[26],"variant":"valid-denominator"},"Current failed variant")
    serialized=json.loads(json.dumps(protocol.sanitize({"state":state,"exception":failure})))
    need(serialized["state"]==state,"Failure evidence remains serializable")
    need(protocol.AUDIT=={"report_validation_calls":0,"numeric_reconstructions_started":0,"numeric_reconstructions_completed":0},"No actual numeric audit in storage stub")
    return {"status":"passed","scope":"storage unit only; validate_report stub, no driver numeric stages",
            "stub_calls":len(calls),"controlled_exception":failure,"saved_in_memory_evidence":serialized,
            "new_fd_coordinates":0,"numeric_reconstructions":0}

def main():
    if not __debug__:raise RuntimeError("Run this audit in normal Python")
    if OUT.exists():raise FileExistsError(OUT)
    result={"schema":"grpo-course-maintenance-check-v1","started_utc":datetime.now(timezone.utc).isoformat(),
            "status":"running","completed":[],"current":None,"execution":{},"script":identity(Path(__file__).resolve())}
    try:
        result["current"]="identity_mapping";result["identity_mapping"]=identity_audit();result["completed"].append(result["current"])
        result["current"]="normal_old_report_cli"
        normal=run_command(["-X","utf8","labs/62-group-relative-objectives/verify_saved.py","labs/62-group-relative-objectives/outputs/cpu-formal-v1"])
        result["execution"]["normal_old_report_cli"]=normal
        need(normal["returncode"]==0,"Old report verification exit")
        parsed=json.loads(normal["stdout"])
        need(parsed["status"]=="verified" and parsed["checks"]==28,"Old report verification passed")
        need(parsed["generation_identity_mode"]=="known-cpu-formal-v1-archived-source","Known archive route")
        need(parsed["audit_counters_this_process"]=={"report_validation_calls":1,"numeric_reconstructions_started":1,"numeric_reconstructions_completed":1},"One saved reconstruction")
        result["completed"].append(result["current"])
        target="labs/62-group-relative-objectives/outputs/maintenance-o-must-not-exist"
        need(not (ROOT/target).exists(),"Unused optimized rejection target")
        for name,args in [("optimized_run_rejected",["labs/62-group-relative-objectives/run_lab.py","--output-dir",target]),
                          ("optimized_verify_rejected",["labs/62-group-relative-objectives/verify_saved.py","labs/62-group-relative-objectives/outputs/cpu-formal-v1"])]:
            result["current"]=name;entry=run_command(["-O","-X","utf8",*args]);result["execution"][name]=entry
            need(entry["returncode"]!=0 and "Lab62 requires normal Python" in entry["stderr"] and entry["stdout"]=="","Early optimized-mode rejection")
            need(not (ROOT/target).exists(),"No output directory in optimized mode")
            result["completed"].append(name)
        result["current"]="storage_later_failure";result["storage_later_failure"]=storage_stub();result["completed"].append(result["current"])
        result["status"]="passed";result["current"]=None
        result["budget"]={"normal_saved_reconstructions":1,"fixed_fd_coordinate_replays":4,"different_new_fd_coordinates":0,
                          "optimized_mode_cli_rejections":2,"storage_stub_failures":1,"full_new_formal_runs":0,
                          "autograd_calls":0,"optimizer_steps":0,"critic_steps":0,"rollout_samples":0}
    except Exception:
        result["status"]="failed";result["exception"]=traceback.format_exc();raise
    finally:
        result["finished_utc"]=datetime.now(timezone.utc).isoformat()
        with OUT.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps({"status":result["status"],"completed":result["completed"],"result":identity(OUT)}))

if __name__=="__main__":main()
