"""Concurrent authored rank controls and focused review/collector boundary checks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, write
from batch_common_v1 import lease, load_plan, open_batch, rank_key
from bounded_process_v1 import run_bounded
from collect_batch_v1 import collect, inspect_job, summarize
from probe_batch_v1 import AuthorExecutor
from review_job_v1 import review_job
from run_rank_v1 import run_job, run_rank


def probe(plan_path, output):
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("batch_common_v1.py", "run_rank_v1.py", "collect_batch_v1.py", "review_job_v1.py", "freeze_batch_plan_v1.py",
                 "probe_batch_extensions_v1.py", "probe_batch_v1.py", "batch_control_actor_v1.py"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    checks = []
    def check(name, value):
        require(value, name)
        checks.append(name)
    try:
        plan = load_plan(plan_path)
        model_dir = ROOT / ".references/multimodal-resolution/qwen2-vl-code-v1/model"
        root = open_batch(output / "batch", plan, model_dir, "authored_control")
        def launch(rank):
            return run_bounded([sys.executable, "-X", "utf8", str(LAB / "probe_batch_extensions_v1.py"),
                                "--rank-worker", str(rank), "--plan", str(Path(plan_path).resolve()),
                                "--output", str(root)], output / ("rank-owner-" + str(rank)), timeout_seconds=60)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(launch, r) for r in (0, 1)]
            receipts = [f.result() for f in futures]
        check("two actual rank owner processes terminate successfully", all(r["exit_code"] == 0 and r["tree_stopped_confirmed"] for r in receipts))
        check("rank owner time windows overlap", max(r["utc_start_ns"] for r in receipts) < min(r["utc_end_ns"] for r in receipts))
        jobs = [j for j in plan["jobs"] if j["profile"] == "replica2-fp32" and j["role"] == "warmup" and j["family"] == "atomic"]
        rows = [inspect_job(root, plan, j) for j in jobs]
        check("two separate rank workspaces hold authored candidates and no saves", len(rows) == 2 and all(r["state"] == "accepted" and not r["saved"] and len(r["attempts"]) == 1 for r in rows))
        row, job = rows[0], jobs[0]
        request = dict(plan_sha256=plan["plan_sha256"], job_id=job["job_id"], candidate_sha256=row["candidate_sha256"], packet_sha256=row["packet_sha256"],
                       assessment=dict(reviewer="Lab123 author control", reviewer_origin="author_control", answer_verdict="incorrect", reason="900克为刻意写入的错误断言。"),
                       claim_reviews=[dict(claim_index=9, verdict="unsupported", reason="错误的评审覆盖索引控制。")], no_claims_reason=None)
        try:
            review_job(plan_path, root, request)
            raise AssertionError("bad claim index accepted")
        except ValueError as exc:
            check("invalid review coverage leaves no pinned request", "coverage" in str(exc) and not (root / "jobs" / job["job_id"] / "review/request.json").exists())
        request["claim_reviews"][0].update(claim_index=0, reason="原文没有900克结论。")
        review_job(plan_path, root, request)
        check("corrected explicit review can commit", inspect_job(root, plan, job)["semantic_review"] == "unsupported")
        database = root / "jobs" / job["job_id"] / "workspace/app.sqlite3"
        before = database.read_bytes()
        executor = AuthorExecutor([])
        with lease(root / "ranks" / rank_key(job["profile"], job["rank"]) / "rank-lock.sqlite3"):
            with patch("collect_batch_v1.process_status", return_value={"state": "liveness_unknown", "tree_stopped_confirmed": False}):
                pending = run_job(root, plan, job, _control_executor=executor)
        check("unknown liveness causes no workspace writes or child launch", pending["state"] == "pending_process" and executor.launches == 0 and database.read_bytes() == before)
        # Pure summary contract, explicitly simulated row and never saved as a model run.
        simulated = deepcopy(inspect_job(root, plan, job))
        simulated.update(execution_kind="local_model", semantic_review="supported", assessment={"answer_verdict": "correct"})
        check("even assessed warmup cannot create quality rate", summarize([simulated])["quality_groups"][0]["quality_rate"] is None)
        collected = collect(plan_path, root, output / "collection")
        check("concurrent controls preserve all missing jobs", collected["summary"]["states"] == {"not_attempted": 934, "accepted": 2})
        report = dict(passed=True, checks=checks, receipts=receipts, authored_attempt_launches=2, rank_owner_launches=2,
                      actual_model_forward_calls=0, actual_GPU_operations=0,
                      synthetic_summary_control="one in-memory row only; not model evidence")
    except Exception as exc:
        report = dict(passed=False, checks=checks, error=str(exc), traceback=traceback.format_exc(), actual_model_forward_calls=0)
    write(output / "report.json", report)
    write(output / "manifest.json", {"files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({"passed": report["passed"], "checks": len(checks), "error": report.get("error")}).decode())
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--rank-worker", type=int)
    args = parser.parse_args()
    if args.rank_worker is not None:
        outcome = run_rank(args.plan, args.output, "replica2-fp32", args.rank_worker,
                           ROOT / ".references/multimodal-resolution/qwen2-vl-code-v1/model", 1,
                           _control_executor=AuthorExecutor(["accepted_wrong_claim"]))
        print(canonical(outcome).decode())
    else:
        raise SystemExit(probe(args.plan, args.output))
