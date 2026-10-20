"""Read authoritative operations against ALL frozen jobs; never drop failures or missing ranks."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sqlite3
import time

from common_v1 import canonical, new_output, read, require, write
from batch_common_v1 import classify, lease, load_plan, process_status, rank_key, validate_root


def inspect_job(root, plan, job):
    from workspace_asr_v1 import ASRWorkspace
    root = Path(root)
    folder = root / "jobs" / job["job_id"]
    row = dict(job=job, state="not_attempted", terminal=False, attempts=[], selected_attempt=None,
               saved=False, initial_saved_review_state=None, semantic_review="unreviewed", assessment=None,
               execution_kind=read(root / "binding.json")["execution_kind"])
    if not folder.exists():
        return row
    if not (folder / "job.json").exists():
        row["state"] = "initialization_pending"
        return row
    require(read(folder / "job.json") == job, "job identity mismatch")
    require(all(p.name in ("attempt-1", "attempt-2") for p in folder.glob("attempt-*")), "attempt limit exceeded")
    workspace = folder / "workspace"
    if not (workspace / "app.sqlite3").exists():
        row["state"] = "initialization_pending"
        return row
    with sqlite3.connect((workspace / "app.sqlite3").as_uri() + "?mode=ro", uri=True) as con:
        enabled = con.execute("SELECT name FROM sqlite_master WHERE name='mm_records'").fetchone()
    if not enabled:
        row["state"] = "initialization_pending"
        return row
    with ASRWorkspace(workspace) as app:
        for number in (1, 2):
            receipt = app.operation("prepare-" + str(number))
            if receipt["outcome"] == "not_found":
                break
            if receipt.get("visibility") == "redacted":
                row.update(state="source_redacted", terminal=True)
                return row
            aid = receipt["result"]["attempt_id"]
            af = folder / ("attempt-" + str(number))
            if (af / "prepare.json").exists():
                require(read(af / "prepare.json") == receipt, "prepare receipt differs")
            started = app.operation("run-" + str(number))
            model = {"state": "model_not_started"} if started["outcome"] == "not_found" else app.read_model(aid)
            if model.get("run"):
                require(model["run"]["execution_kind"] == row["execution_kind"] and model["run"]["settings"] == job["settings"], "run binding differs")
            process = process_status(af)
            decision = classify(model, process)
            row["attempts"].append(dict(number=number, attempt_id=aid, decision=decision, process=process,
                                        registered_model_run=model.get("run") is not None,
                                        result_report=(model.get("result") or {}).get("report"),
                                        actual_launch_recorded=(af / "execution/launch/started.json").exists()))
            if decision["state"] == "accepted":
                require(number == 1 or row["attempts"][0]["decision"]["retry"], "second attempt without eligible first failure")
                require(not (folder / ("attempt-" + str(number + 1))).exists(), "attempt after accepted candidate")
                current = app.read_attempt(aid)
                candidate = current["candidate"]
                row.update(selected_attempt=number, candidate_sha256=candidate["raw_sha256"],
                           packet_sha256=current["packet"]["packet_sha256"],
                           semantic_review=(current["review"] or {}).get("overall", "unreviewed"))
                saved = app.operation("save-selected")
                if saved["outcome"] != "not_found":
                    note = app.read_note("note-" + job["job_id"], saved["result"]["revision_id"])["note"]
                    require(note["attempt_id"] == aid and note["candidate_sha256"] == row["candidate_sha256"]
                            and note["packet_id"] == row["packet_sha256"], "saved note differs")
                    row.update(saved=True, initial_saved_review_state=note["review_snapshot"]["overall"])
                review_path = folder / "review/request.json"
                rr = app.operation("review-selected")
                if review_path.exists() and rr["outcome"] != "not_found":
                    request = read(review_path)
                    require(request["candidate_sha256"] == row["candidate_sha256"] and request["packet_sha256"] == row["packet_sha256"]
                            and request["plan_sha256"] == plan["plan_sha256"] and request["job_id"] == job["job_id"], "review request binding")
                    require(current["review"] is not None and current["review"]["review_id"] == rr["result"]["review_id"], "review head differs")
                    row["assessment"] = request["assessment"]
                row.update(state="accepted" if (row["saved"] or not job["save_requested"]) else "save_pending",
                           terminal=row["saved"] or not job["save_requested"])
                break
            row["state"] = decision["state"]
            row["terminal"] = decision["state"] == "failed" and (not decision["retry"] or number == 2)
            if number == 1 and not decision["retry"]:
                require(not (folder / "attempt-2").exists(), "ineligible retry")
                break
    return row


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        j = row["job"]
        groups[(j["profile"], j["family"], j["role"], j["repeat"])].append(row)
    summaries = []
    for key, group in sorted(groups.items()):
        model_only = [r for r in group if r["execution_kind"] == "local_model"]
        assessed = [r for r in model_only if r["assessment"] is not None]
        correct = [r for r in assessed if r["assessment"]["answer_verdict"] == "correct"]
        fully_supported = [r for r in correct if r["semantic_review"] in ("supported", "not_applicable")
                           and (r["saved"] or not r["job"]["save_requested"])]
        summaries.append(dict(profile=key[0], family=key[1], role=key[2], repeat=key[3],
                              expected=len(group), states=dict(Counter(r["state"] for r in group)),
                              explicit_model_assessments=len(assessed), correct_assessed_model_answers=len(correct),
                              supported_correct_and_save_satisfied=len(fully_supported),
                              quality_rate=None if key[2] != "measured" or not assessed else len(fully_supported) / len(group),
                              warmup_excluded_from_quality=key[2] == "warmup",
                              denominator_includes_missing_failed_unreviewed=True,
                              unique_parents=len({r["job"]["question_id"].split("-")[0] for r in group}),
                              repeats_are_not_independent_materials=True))
    processes = [a["process"] for r in rows for a in r["attempts"]]
    finals = [p for p in processes if "final_accounting" in p]
    resources = dict(attempts_with_final_accounting=len(finals),
                     attempts_without_final_accounting=len(processes) - len(finals),
                     sum_owned_process_wall_seconds=sum(p["elapsed_seconds"] for p in finals),
                     sum_job_user_seconds=sum(p["final_accounting"]["user_cpu_seconds"] for p in finals),
                     sum_job_kernel_seconds=sum(p["final_accounting"]["kernel_cpu_seconds"] for p in finals),
                     maximum_peak_job_memory_bytes=max((p["final_accounting"]["peak_job_memory_bytes"] for p in finals), default=None),
                     scope="all recorded attempts including failed; Job peak is not RSS/VRAM; sums are not global throughput",
                     global_throughput=None)
    return dict(expected_jobs=len(rows), states=dict(Counter(r["state"] for r in rows)),
                quality_groups=summaries, resources=resources,
                actual_launches_recorded=sum(a["actual_launch_recorded"] for r in rows for a in r["attempts"]),
                registered_runs=sum(a["registered_model_run"] for r in rows for a in r["attempts"]),
                origin="authored controls excluded from model quality",
                measured_jobs=sum(r["job"]["role"] == "measured" for r in rows),
                snapshot_scope="each rank read under its lease; ranks may have different snapshot times")


def collect(plan_path, root, output):
    plan = load_plan(plan_path)
    root = Path(root).resolve()
    validate_root(root, plan)
    output = new_output(output)
    rows, ranks = [], []
    jobs_by_rank = defaultdict(list)
    for job in plan["jobs"]:
        jobs_by_rank[rank_key(job["profile"], job["rank"])].append(job)
    for key, jobs in jobs_by_rank.items():
        lock = root / "ranks" / key / "rank-lock.sqlite3"
        try:
            with lease(lock):
                snapshot = [inspect_job(root, plan, job) for job in jobs]
                rows.extend(snapshot)
                ranks.append(dict(key=key, state="not_started" if all(r["state"] == "not_attempted" for r in snapshot) else "observed",
                                  utc_ns=time.time_ns()))
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc):
                raise
            ranks.append(dict(key=key, state="busy", utc_ns=time.time_ns()))
            for job in jobs:
                rows.append(dict(job=job, state="rank_busy", terminal=False, attempts=[], selected_attempt=None,
                                 saved=False, semantic_review="unreviewed", assessment=None,
                                 execution_kind=read(root / "binding.json")["execution_kind"]))
    require(len(rows) == len({r["job"]["job_id"] for r in rows}) == 936, "collector denominator")
    report = dict(schema="lab123-batch-collection-v1", plan_sha256=plan["plan_sha256"],
                  batch_binding=read(root / "binding.json"), ranks=ranks, rows=rows, summary=summarize(rows))
    write(output / "report.json", report)
    write(output / "summary.json", report["summary"])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "root", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    print(canonical(collect(args.plan, args.root, args.output)["summary"]).decode())
