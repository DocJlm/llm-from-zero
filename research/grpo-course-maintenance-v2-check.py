"""N3 AST and file-identity audit only; imports no Lab module and executes no objective."""
import argparse
import ast
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/62-group-relative-objectives"
TARGET=ROOT/"research/reading/grpo-course-maintenance-v2-check.json"
OLD_FREEZE=ROOT/"research/reading/grpo-course-freeze.json"
OLD_FREEZE_SHA="c798e05aa3eb5d0410b936b676ca9fdf2e1316b30b05da706cd996e77e72aeb0"
OLD_PROTOCOL_SHA="95bde1cdd2a426969a03417d56900911e409ca206ea13fbdad377128f9648321"
OLD_PLAN_SHA="573096adada13f28145c50c0b0f3a0d9d1549327812ee482594d54704c710f7e"
OLD_MAINTENANCE_SHA="9d314d895c4464955dd9e4264a1da20b7da40e85f7acafcf1b334b80538fac74"

def identity(path):
    b=path.read_bytes();return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def need(value,label):
    if not value:raise ValueError(label)

def inspect():
    archive=LAB/"archived-source/maintenance-v1/protocol.py";current=LAB/"protocol.py"
    prior=identity(archive)
    need((prior["bytes"],prior["sha256"])==(13146,OLD_PROTOCOL_SHA),"Exact maintenance-v1 protocol archive")
    source=archive.read_text(encoding="utf-8")
    old_path='"run_plan":"research/reading/grpo-course-maintenance-run-plan.json"'
    new_path='"run_plan":"research/reading/grpo-course-maintenance-run-plan-v2.json"'
    return_line='    return sources,provenance\n'
    guard='    if canonical(provenance["approval"])!=canonical(plan["approval"]):raise ValueError("Known legacy approval identity")\n'
    need(source.count(old_path)==1 and source.count(return_line)==1,"Unique intended changes")
    revised=source.replace(old_path,new_path).replace(return_line,guard+return_line)
    need(revised.encode("utf-8")==current.read_bytes(),"Exactly two narrow source changes")
    tree=ast.parse(current.read_text(encoding="utf-8"))
    legacy=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="legacy_identities")
    expected_guard=ast.parse(guard.strip()).body[0]
    need(ast.dump(legacy.body[-2])==ast.dump(expected_guard),"Complete approval identity checked immediately before return")
    need(isinstance(legacy.body[-1],ast.Return),"Legacy return follows guard")
    config=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="PROVENANCE" for t in n.targets))
    provenance=ast.literal_eval(config.value)
    need(provenance["run_plan"]=="research/reading/grpo-course-maintenance-run-plan-v2.json","Current plan binding")
    fixed_plan=ROOT/"research/reading/grpo-course-run-plan.json"
    need(identity(fixed_plan)["sha256"]==OLD_PLAN_SHA,"Fixed historical run-plan")
    history=json.loads(fixed_plan.read_text(encoding="utf-8"))
    approval=identity(ROOT/provenance["approval"])
    need(approval==history["approval"],"Current approval exactly equals fixed historical approval")
    old_maintenance=ROOT/"research/reading/grpo-course-maintenance-run-plan.json"
    need(identity(old_maintenance)["sha256"]==OLD_MAINTENANCE_SHA,"Maintenance-v1 plan unchanged")
    plan_path=ROOT/provenance["run_plan"];plan=json.loads(plan_path.read_text(encoding="utf-8"))
    names=["fixture.json","mechanisms.py","oracle.py","checks.py","protocol.py","run_lab.py"]
    expected_sources=[identity(LAB/name) for name in names]
    need(plan["generation_sources"]==expected_sources,"Exact six current generation identities")
    need(plan["approval"]==approval,"V2 plan approval identity")
    need(plan["historical_plan"]==identity(fixed_plan),"V2 historical plan identity")
    need(plan["prior_maintenance_plan"]==identity(old_maintenance),"V2 prior plan identity")
    need(plan["verification_tool"]==identity(LAB/"verify_saved.py"),"Verification tool unchanged")
    need(identity(OLD_FREEZE)["sha256"]==OLD_FREEZE_SHA,"Original author freeze bytes")
    frozen=json.loads(OLD_FREEZE.read_text(encoding="utf-8"));mappings=[]
    live_protocol=current.relative_to(ROOT).as_posix()
    for row in frozen["products"]+frozen["dependencies"]:
        actual_path=archive if row["path"]==live_protocol else ROOT/row["path"]
        actual=identity(actual_path)
        need((actual["bytes"],actual["sha256"])==(row["bytes"],row["sha256"]),"Old author item "+row["path"])
        mappings.append({"historical":row,"resolved":actual})
    need(len(frozen["products"])==40 and len(frozen["dependencies"])==6,"Old author inventory")
    need(sum(r["historical"]["path"]!=r["resolved"]["path"] for r in mappings)==1,"Only protocol remapped")
    for row in frozen["historical_numerical_mapping"]:
        need(identity(ROOT/row["resolved"]["path"])==row["resolved"],"Earlier numerical historical mapping unchanged")
    return {"source_ast":"passed","exact_source_changes":2,"new_protocol":identity(current),"archive":prior,
            "historical_approval":history["approval"],"actual_approval":approval,"new_source_plan":identity(plan_path),
            "generation_sources":expected_sources,"old_author_freeze":identity(OLD_FREEZE),
            "old_author_products":40,"old_author_dependencies":6,"old_author_mapping":mappings,
            "earlier_numerical_mapping_rows":len(frozen["historical_numerical_mapping"]),
            "budget":{"cli_runs":0,"fd_coordinates":0,"objective_recomputations":0,"fault_injections":0,
                      "autograd_calls":0,"optimizer_steps":0,"rollout_samples":0}}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--verify",action="store_true");args=parser.parse_args()
    evidence=inspect()
    if args.verify:
        prior=json.loads(TARGET.read_text(encoding="utf-8"))
        need(prior["status"]=="passed" and prior["evidence"]==evidence,"Saved static evidence matches")
    else:
        result={"schema":"grpo-course-maintenance-v2-static-check","created_utc":datetime.now(timezone.utc).isoformat(),
                "status":"passed","scope":"AST, exact text diff and source hashes only; no Lab imports or execution.",
                "evidence":evidence}
        with TARGET.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps({"status":"passed-static-only","check":identity(TARGET),"protocol":evidence["new_protocol"]}))

if __name__=="__main__":main()
