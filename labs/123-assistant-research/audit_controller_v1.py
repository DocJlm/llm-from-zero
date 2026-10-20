"""Read frozen control evidence, live OS identities, SQL results and the full planned matrix."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, sha, verify_manifest, write
from windows_job_v1 import same_process_alive, observe_job


def sql_records(folder):
    path = Path(folder) / "workspace/app.sqlite3"
    before = sha(path.read_bytes())
    records = {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as con:
        require(con.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "database integrity")
        for kind, key, raw, digest in con.execute("SELECT kind,id,payload,sha256 FROM mm_records"):
            require(sha(raw) == digest, "record digest")
            records[(kind, key)] = json.loads(raw)
        for digest, raw in con.execute("SELECT sha256,body FROM mm_blobs"):
            require(sha(raw) == digest, "blob digest")
    require(sha(path.read_bytes()) == before, "audit wrote database")
    return records


def audit(controls, model, recovery, plan_folder, output):
    controls, model, recovery, plan_folder = map(lambda p: Path(p).resolve(), (controls, model, recovery, plan_folder))
    for folder in (controls, model, recovery):
        verify_manifest(folder)
    output = new_output(output)
    (output / "audit_controller_v1.py").write_bytes(Path(__file__).read_bytes())
    (output / "common_v1.py").write_bytes((LAB / "common_v1.py").read_bytes())
    launches = []
    for root in (controls, model, recovery):
        for path in root.rglob("started.json"):
            start = read(path)
            require(start["job_assigned"] and start["created_suspended"], "initial containment")
            require(read(path.parent / "resumed.json")["previous_suspend_count"] == 1, "primary thread resume")
            release = read(path.parent / "release.json")
            require(release["job_name"] == start["job_name"] and release["request_sha256"] == sha((path.parent / "request.json").read_bytes()), "release binding")
            kernel = observe_job(start["job_name"])
            require(kernel.get("active_processes") == 0 and same_process_alive(start["process"]) is False, "recorded process remains live")
            gateway = read(path.parent / "gateway-member.json")
            require(same_process_alive(gateway) is False, "actual interpreter remains live")
            samples = [json.loads(line) for line in (path.parent / "resources.jsonl").read_text(encoding="utf-8").splitlines()]
            require(samples and all(samples[i]["elapsed_seconds"] <= samples[i + 1]["elapsed_seconds"] for i in range(len(samples)-1)), "sample order")
            for field in ("user_cpu_seconds", "kernel_cpu_seconds", "total_processes"):
                require(all(samples[i][field] <= samples[i+1][field] for i in range(len(samples)-1)), "job accounting decreased")
            final = read(path.parent / "final.json") if (path.parent / "final.json").exists() else None
            if final:
                require(final["tree_stopped_confirmed"] and final["final_accounting"]["active_processes"] == 0, "termination receipt")
                require(final["sample_count"] == len(samples), "resource sample count")
                if final["status"] == "timed_out":
                    require(final["stop_requested_at_seconds"] >= final["timeout_seconds"], "premature timeout")
            launches.append(dict(path=path.relative_to(ROOT).as_posix(), samples=len(samples),
                                 current_job=kernel, terminal_receipt=final is not None,
                                 requested_seconds=start["deadline_seconds"]))
    for root in (controls, recovery):
        for file in root.rglob("*-identity.json"):
            require(same_process_alive(read(file)) is False, "fixture descendant still live")
    require(len(read(controls / "report.json")["checks"]) == 13
            and all(x["passed"] for x in read(controls / "report.json")["checks"]), "control coverage")
    records = sql_records(model)
    runs = [r for (k,_),r in records.items() if k == "model_run"]
    results = [r for (k,_),r in records.items() if k == "model_result"]
    require(len(runs) == len(results) == 1 and runs[0]["execution_kind"] == "local_model", "real attempted entry count")
    require(results[0]["state"] == "generation_failed" and results[0]["report"]["error"]["code"] == "model_file_missing"
            and results[0]["report"]["model_loaded"] is False and results[0]["report"]["model_execution"] == "not_started", "real failure boundary")
    require(not any(k in ("candidate", "note") for k,_ in records), "failed model produced answer/note")
    first, second = read(model / "first-observation.json"), read(model / "second-observation.json")
    require(first["launched_now"] and not second["launched_now"] and first["after"] == second["after"], "same operation replay")
    require(first["process"]["timeout_seconds"] == 300 and first["process"]["exit_code"] == 3, "real launcher configuration")
    control_records = sql_records(recovery)
    control_results = [r for (k,_),r in control_records.items() if k == "model_result"]
    require(len(control_results) == 1 and control_results[0]["report"]["execution_kind"] == "authored_control"
            and control_results[0]["report"]["termination"] == "abandoned", "reconciled author control")
    require(read(recovery / "live-reconcile-rejection.json")["database_unchanged"], "live reconciliation wrote database")
    require(("operation", "run-recovery-abandon") in control_records, "abandon receipt absent")
    plan = read(plan_folder / "plan.json")
    require(plan["plan_sha256"] == sha(canonical({k:v for k,v in plan.items() if k != "plan_sha256"})), "plan digest")
    for entry in plan["execution_sources"]:
        require(identity(ROOT / entry["path"]) == entry, "execution source drift")
    expected_profiles = {"cpu-fp32":(1,"cpu","float32"), "gpu-fp32":(1,"cuda","float32"),
                         "gpu-bf16":(1,"cuda","bfloat16"), "replica2-fp32":(2,"cuda","float32"),
                         "replica4-fp32":(4,"cuda","float32")}
    observed_profiles = {p["id"]:(p["world_size"],p["device_kind"],p["dtype"]) for p in plan["protocol"]["profiles"]}
    require(observed_profiles == expected_profiles and len(plan["inputs"]) == 60, "profile/input matrix")
    expected = set()
    for profile,(world,kind,dtype) in expected_profiles.items():
        for rank in range(world):
            for family in ("atomic","adjacent","image-full","image-number"):
                key = next(k for k,v in plan["inputs"].items() if v["family"] == family and v["question_id"] == "P01-direct")
                expected.add((profile,rank,"warmup",0,key))
        for repeat in (1,2,3):
            for key,entry in plan["inputs"].items():
                rank = int.from_bytes(hashlib.sha256(entry["question_id"].encode()).digest(),"big") % world
                expected.add((profile,rank,"measured",repeat,key))
    observed = [(j["profile"],j["rank"],j["role"],j["repeat"],j["input_key"]) for j in plan["jobs"]]
    require(len(observed) == len(set(observed)) == len(expected) == 936 and set(observed) == expected, "job union/duplicates/missing rank")
    for j in plan["jobs"]:
        key = {k:j[k] for k in ("profile","rank","role","repeat","input_key")}
        require(j["job_id"] == "job-" + sha(canonical(key))[:24], "job identity")
        world, kind, dtype = expected_profiles[j["profile"]]
        require(j["settings"]["device"] == ("cpu" if kind == "cpu" else "cuda:"+str(j["rank"]))
                and j["settings"]["dtype"] == dtype, "device binding")
        require(j["save_requested"] == (j["role"] == "measured" and j["family"] in ("atomic","adjacent")), "save condition")
    require(sum(j["role"] == "measured" for j in plan["jobs"]) == 900
            and sum(j["save_requested"] for j in plan["jobs"]) == 720, "denominator")
    for folder in (controls, model, recovery):
        verify_manifest(folder)
    result = dict(passed=True, launches=launches, planned_jobs=936, measured_jobs=900,
                  warmup_jobs=36, actual_full_plan_jobs_executed=0,
                  registered_local_model_failure_probes=1, registered_author_recovery_controls=1,
                  model_forward_calls=0, all_observed_owned_processes_terminal=True,
                  no_model_quality_claim=True, scope="separate same-author OS/SQL/matrix audit; rank runner and max-two-attempt coordinator remain next work")
    write(output / "audit.json", result)
    print(canonical({"passed":True,"launches":len(launches),"planned_jobs":936,"model_forward_calls":0}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("controls","model","recovery","plan","output"):
        parser.add_argument("--"+name,required=True)
    args = parser.parse_args()
    audit(args.controls,args.model,args.recovery,args.plan,args.output)
