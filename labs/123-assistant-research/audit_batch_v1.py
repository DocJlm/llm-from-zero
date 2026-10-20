"""Independent raw SQL/blob, OS lifetime, frozen matrix and cost arithmetic audit."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, sha, verify_manifest, write
from windows_job_v1 import observe_job, same_process_alive


def audit(main, failed_extension, extension, output):
    folders = [Path(p).resolve() for p in (main, failed_extension, extension)]
    output = new_output(output)
    (output / "audit_batch_v1.py").write_bytes(Path(__file__).read_bytes())
    (output / "common_v1.py").write_bytes((LAB / "common_v1.py").read_bytes())
    for folder in folders:
        verify_manifest(folder)
    source_checks = []
    original = read(LAB / "research-plan-v1/plan.json")
    for folder, version in zip(folders, (2, 3, 4)):
        plan = read(LAB / f"research-plan-v{version}/plan.json")
        require(sha(canonical({k:v for k,v in plan.items() if k != "plan_sha256"})) == plan["plan_sha256"], "plan hash")
        for key in ("protocol", "inputs", "jobs", "bindings"):
            require(plan[key] == original[key], "changed scientific condition")
        for entry in plan["execution_sources"]:
            snapshot = folder / "sources" / Path(entry["path"]).name
            candidate = snapshot if snapshot.exists() else ROOT / entry["path"]
            require(candidate.stat().st_size == entry["bytes"] and sha(candidate.read_bytes()) == entry["sha256"], "execution source version mismatch")
        source_checks.append(dict(plan_version=version, plan_sha256=plan["plan_sha256"], sources=len(plan["execution_sources"])))
    jobs = {j["job_id"]:j for j in original["jobs"]}
    profiles = {p["id"]:p for p in original["protocol"]["profiles"]}
    for job in jobs.values():
        base = {k:job[k] for k in ("profile", "rank", "role", "repeat", "input_key")}
        require(job["job_id"] == "job-" + sha(canonical(base))[:24], "job identity")
        if job["role"] == "measured":
            require(job["rank"] == int(hashlib.sha256(job["question_id"].encode()).hexdigest(), 16) % profiles[job["profile"]]["world_size"], "rank partition")
    require(len(jobs) == 936 and sum(j["role"] == "measured" for j in jobs.values()) == 900, "full matrix")
    lock = read(LAB / "source-lock-v1.json")
    require(all(identity(ROOT / e["path"]) == e for e in lock["files"]), "old source changed")
    launches, workspaces = [], []
    total_kinds = Counter()
    for folder in folders:
        for start_path in sorted(folder.rglob("started.json")):
            start = read(start_path)
            final = read(start_path.parent / "final.json")
            require(start["created_suspended"] and start["job_assigned"] and final["tree_stopped_confirmed"], "containment/termination")
            require(observe_job(start["job_name"]).get("active_processes") == 0
                    and same_process_alive(start["process"]) is False
                    and same_process_alive(read(start_path.parent / "gateway-member.json")) is False, "live recorded process")
            require(final["final_accounting"]["active_processes"] == 0, "terminal active children")
            launches.append(dict(path=start_path.relative_to(ROOT).as_posix(), exit_code=final["exit_code"], current_tree_stopped=True,
                                 nested_owner="rank-owner-" in str(start_path), elapsed_seconds=final["elapsed_seconds"]))
        for database in sorted(folder.rglob("workspace/app.sqlite3")):
            before = sha(database.read_bytes())
            job_folder = database.parent.parent
            job = read(job_folder / "job.json")
            require(job == jobs[job["job_id"]], "workspace job binding")
            records, blobs = {}, {}
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as con:
                require(con.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "SQL integrity")
                for kind, key, raw, digest in con.execute("SELECT kind,id,payload,sha256 FROM mm_records"):
                    require(sha(raw) == digest, "record digest")
                    records[(kind,key)] = json.loads(raw)
                for digest, raw in con.execute("SELECT sha256,body FROM mm_blobs"):
                    require(sha(raw) == digest, "blob digest")
                    blobs[digest] = raw
                heads = con.execute("SELECT kind,id,target FROM mm_heads").fetchall()
            require(sha(database.read_bytes()) == before, "audit changed DB")
            counts = Counter(k for k,_ in records)
            require(1 <= counts["attempt"] <= 2 and counts["model_run"] == counts["model_result"], "attempt cap/result count")
            require(counts["review"] <= 1 and counts["note"] <= 1, "duplicate review/save")
            for (kind,key), record in records.items():
                if kind == "model_run":
                    require(record["execution_kind"] == "authored_control" and record["settings"] == job["settings"], "control origin/settings")
                elif kind == "model_result":
                    require(record["report"]["execution_kind"] == "authored_control" and record["report"]["model_forward_calls"] == 0, "model execution falsely claimed")
                elif kind == "packet":
                    packet = record["packet"]
                    require(sha(canonical(packet["model_input"])) == original["inputs"][job["input_key"]]["model_input_sha256"], "frozen input projection")
                elif kind == "candidate":
                    require(record["origin"] == "authored_control" and record["check"]["mechanical_status"] == "passed", "candidate origin")
                    require("900克" in json.loads(blobs[record["raw_sha256"]])["claims"][0]["text"], "authored wrong-claim fixture")
                elif kind == "note":
                    require(record["review_snapshot"] == {"overall":"unreviewed"} and record["revision"] == 1, "initial note overwritten/reviewed")
                    require(record["candidate_sha256"] == records[("candidate",record["attempt_id"])]["raw_sha256"], "note candidate binding")
                elif kind == "review":
                    require(record["overall"] == "unsupported" and record["candidate_sha256"] == records[("candidate",record["attempt_id"])]["raw_sha256"], "explicit unsupported binding")
            for kind,key,target in heads:
                require((kind,target) in records, "broken head")
            total_kinds.update(counts)
            workspaces.append(dict(path=database.relative_to(ROOT).as_posix(), counts=dict(counts), sha256=before))
    arithmetic = []
    for folder, expected in ((folders[0], {"not_attempted":932,"accepted":2,"failed":2}),
                             (folders[2], {"not_attempted":934,"accepted":2})):
        collection = read(folder / "collection/report.json")
        rows = collection["rows"]
        require(len(rows) == len({r["job"]["job_id"] for r in rows}) == 936 and {r["job"]["job_id"] for r in rows} == set(jobs), "dropped/duplicate denominator")
        require(collection["summary"]["states"] == expected and dict(Counter(r["state"] for r in rows)) == expected, "state totals")
        final_paths = list((folder / "batch/jobs").glob("*/attempt-*/execution/launch/final.json"))
        finals = [read(p) for p in final_paths]
        resource = collection["summary"]["resources"]
        require(resource["attempts_with_final_accounting"] == len(finals), "omitted failed cost")
        for summary_key, field in (("sum_job_user_seconds","user_cpu_seconds"),("sum_job_kernel_seconds","kernel_cpu_seconds")):
            require(abs(resource[summary_key] - sum(f["final_accounting"][field] for f in finals)) < 1e-9, "CPU arithmetic")
        require(abs(resource["sum_owned_process_wall_seconds"] - sum(f["elapsed_seconds"] for f in finals)) < 1e-9, "wall arithmetic")
        require(resource["global_throughput"] is None, "false global throughput")
        require(all(g["quality_rate"] is None and g["explicit_model_assessments"] == 0 for g in collection["summary"]["quality_groups"]), "control counted as model score")
        arithmetic.append(dict(folder=folder.relative_to(ROOT).as_posix(), states=expected, attempts=len(finals), resources=resource))
    require(read(folders[0] / "report.json")["passed"] and not read(folders[1] / "report.json")["passed"]
            and read(folders[2] / "report.json")["passed"], "phase result honesty")
    report = dict(passed=True, planned_jobs=936, source_checks=source_checks, launches=launches, workspaces=workspaces,
                  aggregate_record_counts=dict(total_kinds), arithmetic=arithmetic,
                  actual_model_forward_calls=0, actual_GPU_operations=0,
                  no_resource_sum_across_nested_owner_and_child_jobs=True)
    write(output / "report.json", report)
    write(output / "manifest.json", {"files":[identity(p,output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical(dict(passed=True, OS_launches_checked=len(launches), workspaces=len(workspaces), counts=dict(total_kinds))).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("main", "failed-extension", "extension", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    audit(args.main, args.failed_extension, args.extension, args.output)
