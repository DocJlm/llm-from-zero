"""Finite real-process authored controls. Their candidates/results are never model scores."""
import argparse
from copy import deepcopy
from pathlib import Path
import sqlite3
import sys
import traceback

from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, write
from batch_common_v1 import classify, lease, load_plan, open_batch, rank_key, same_file
from bounded_process_v1 import run_bounded, observe_owner
from collect_batch_v1 import collect, inspect_job
from review_job_v1 import review_job
from run_rank_v1 import run_job, run_rank


class AuthorExecutor:
    def __init__(self, outcomes):
        self.outcomes = outcomes
        self.launches = 0

    def __call__(self, workspace, attempt_id, model_dir, settings, operation_id, output, **kwargs):
        from workspace_asr_v1 import ASRWorkspace
        output = Path(output)
        output.mkdir(parents=True, exist_ok=True)
        number = int(operation_id.split("-")[-1])
        request = dict(workspace=str(workspace), attempt_id=attempt_id, settings=settings,
                       operation_id=operation_id, outcome=self.outcomes[number - 1])
        same_file(output / "author-request.json", request)
        if not (output / "launch").exists():
            process = run_bounded([sys.executable, "-X", "utf8", str(LAB / "batch_control_actor_v1.py"),
                                   "--request", str(output / "author-request.json")], output / "launch", timeout_seconds=30)
            self.launches += 1
        else:
            observed = observe_owner(output / "launch")
            process = observed.get("receipt", observed)
        with ASRWorkspace(workspace) as app:
            start = app.operation(operation_id)
            after = {"state": "model_not_started"} if start["outcome"] == "not_found" else {"model": app.read_model(attempt_id)}
            if "model" in after:
                after["state"] = after["model"]["state"]
        return dict(after=after, process=process, execution_kind="authored_control")


def probe(plan_path, output):
    output = new_output(output)
    for name in ("batch_common_v1.py", "run_rank_v1.py", "collect_batch_v1.py", "review_job_v1.py",
                 "freeze_batch_plan_v1.py", "batch_control_actor_v1.py", "probe_batch_v1.py"):
        (output / "sources").mkdir(exist_ok=True)
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    checks = []
    def check(name, condition):
        require(condition, name)
        checks.append(name)
        write(output / f"check-{len(checks):02d}.json", {"name": name, "passed": True})
    try:
        plan = load_plan(plan_path)
        model_dir = ROOT / ".references/multimodal-resolution/qwen2-vl-code-v1/model"
        root = open_batch(output / "batch", plan, model_dir, "authored_control")
        jobs = [j for j in plan["jobs"] if j["profile"] == "cpu-fp32" and j["role"] == "measured" and j["family"] == "atomic" and j["repeat"] == 1][:4]
        key = rank_key("cpu-fp32", 0)
        with lease(root / "ranks" / key / "rank-lock.sqlite3"):
            executor = AuthorExecutor(["crash_before_start", "accepted_wrong_claim"])
            first = run_job(root, plan, jobs[0], _control_executor=executor)
            check("eligible crash retries exactly once then saves", executor.launches == 2 and first["selected_attempt"] == 2 and first["saved"]["receipt"]["result"]["saved_review_state"] == "unreviewed")
            database = root / "jobs" / jobs[0]["job_id"] / "workspace/app.sqlite3"
            before = database.read_bytes()
            again = run_job(root, plan, jobs[0], _control_executor=executor)
            check("same job reopens original result and save without launch or DB change", executor.launches == 2 and first["saved"] == again["saved"] and before == database.read_bytes())
            executor = AuthorExecutor(["crash_before_start", "crash_before_start"])
            second = run_job(root, plan, jobs[1], _control_executor=executor)
            check("two failures exhaust retry with no third attempt", executor.launches == 2 and second["retry_exhausted"] and not (root / "jobs" / jobs[1]["job_id"] / "attempt-3").exists())
            executor = AuthorExecutor(["missing_weight_control", "accepted_wrong_claim"])
            third = run_job(root, plan, jobs[2], _control_executor=executor)
            check("permanent failure has no retry", executor.launches == 1 and third["state"] == "failed" and not (root / "jobs" / jobs[2]["job_id"] / "attempt-2").exists())
            executor = AuthorExecutor(["accepted_wrong_claim"])
            fourth = run_job(root, plan, jobs[3], _control_executor=executor)
            check("first accepted fixed candidate selected and initially unreviewed", executor.launches == 1 and fourth["selected_attempt"] == 1 and fourth["saved"]["reopened"]["note"]["review_snapshot"] == {"overall": "unreviewed"})
            busy = collect(plan_path, root, output / "busy-collection")
            check("busy rank retains all 184 denominator rows", busy["summary"]["states"].get("rank_busy") == 184 and busy["summary"]["expected_jobs"] == 936)
        current = inspect_job(root, plan, jobs[0])
        request = dict(plan_sha256=plan["plan_sha256"], job_id=jobs[0]["job_id"], candidate_sha256=current["candidate_sha256"], packet_sha256=current["packet_sha256"],
                       assessment=dict(reviewer="Lab123 author mechanism control", reviewer_origin="author_control", answer_verdict="incorrect", reason="固定作者900克断言与原文不符；不评价模型能力。"),
                       claim_reviews=[dict(claim_index=0, verdict="unsupported", reason="引文确实存在，但并不支持900克。")], no_claims_reason=None)
        bad = deepcopy(request)
        bad["candidate_sha256"] = "0" * 64
        try:
            review_job(plan_path, root, bad)
            raise AssertionError("wrong review binding accepted")
        except ValueError as exc:
            check("review rejects another candidate digest", "binding" in str(exc))
        reviewed = review_job(plan_path, root, request)
        db_before = database.read_bytes()
        check("explicit review repeat returns original receipt", review_job(plan_path, root, request) == reviewed and database.read_bytes() == db_before)
        current = inspect_job(root, plan, jobs[0])
        check("semantic unsupported does not overwrite original unreviewed note", current["semantic_review"] == "unsupported" and current["initial_saved_review_state"] == "unreviewed" and current["assessment"]["answer_verdict"] == "incorrect")
        check("live and unknown tree cannot authorize retry", all(not classify({"state": "model_not_started"}, p)["retry"] for p in ({"state": "in_progress"}, {"state": "liveness_unknown"})))
        # Classification against the already recorded genuine missing-weight result; no model rerun.
        old = read(LAB / "results/controlled-model-v1/first-observation.json")
        check("actual historical missing-weight result remains nonretryable", classify(old["after"]["model"], old["process"])["retry"] is False)
        try:
            run_rank(plan_path, root, "replica2-fp32", 2, model_dir, 1, _control_executor=AuthorExecutor([]))
            raise AssertionError("invalid rank accepted")
        except ValueError as exc:
            check("invalid rank rejected before execution", "rank" in str(exc))
        try:
            open_batch(root, plan, model_dir, "local_model")
            raise AssertionError("origin mutation accepted")
        except ValueError as exc:
            check("authored root cannot become model root", "mismatch" in str(exc))
        # Exercise public rank scheduling on a separate author root: one warmup only.
        scheduled = run_rank(plan_path, output / "rank-batch", "cpu-fp32", 0, model_dir, 1,
                             _control_executor=AuthorExecutor(["accepted_wrong_claim"]))
        check("rank runner honors explicit job limit", len(scheduled["outcomes"]) == 1)
        final = collect(plan_path, root, output / "collection")
        check("complete matrix preserves missing and failures", final["summary"]["states"] == {"not_attempted": 932, "accepted": 2, "failed": 2} and final["summary"]["actual_launches_recorded"] == 6)
        check("author controls never count toward model quality", all(g["quality_rate"] is None and g["explicit_model_assessments"] == 0 for g in final["summary"]["quality_groups"]))
        check("failed attempt costs included", final["summary"]["resources"]["attempts_with_final_accounting"] == 6 and final["summary"]["resources"]["sum_owned_process_wall_seconds"] > 0)
        # Tampering controls affect copies of the index binding only, never historical workspaces.
        duplicate = root / "jobs/unplanned-copy"
        duplicate.mkdir()
        try:
            from batch_common_v1 import validate_root
            try:
                validate_root(root, plan)
                raise AssertionError("extra job accepted")
            except ValueError as exc:
                check("unknown duplicate folder is rejected", "unknown/duplicate" in str(exc))
        finally:
            duplicate.rmdir()  # Empty probe-owned directory only.
        report = dict(passed=True, checks=checks, actual_model_forward_calls=0,
                      main_authored_process_launches=6, rank_authored_process_launches=1,
                      genuine_model_run_reused_readonly=str(LAB / "results/controlled-model-v1"))
    except Exception as exc:
        report = dict(passed=False, checks=checks, error=str(exc), traceback=traceback.format_exc(), actual_model_forward_calls=0)
    write(output / "report.json", report)
    write(output / "manifest.json", {"files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({k: v for k, v in report.items() if k not in ("traceback", "checks")} | {"checks": len(checks)}).decode())
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    raise SystemExit(probe(args.plan, args.output))
