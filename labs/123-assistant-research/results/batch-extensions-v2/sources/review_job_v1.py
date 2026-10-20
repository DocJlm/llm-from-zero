"""Explicit bound human/author assessment. Never invoked automatically by rank runner."""
import argparse
import base64
import json
from pathlib import Path

from common_v1 import canonical, read, require
from batch_common_v1 import lease, load_plan, rank_key, same_file, validate_root
from collect_batch_v1 import inspect_job


def review_job(plan_path, root, request):
    plan = load_plan(plan_path)
    root = Path(root).resolve()
    b = validate_root(root, plan)
    require(set(request) == {"plan_sha256", "job_id", "candidate_sha256", "packet_sha256", "assessment",
                             "claim_reviews", "no_claims_reason"}, "review request fields")
    require(request["plan_sha256"] == plan["plan_sha256"], "review plan binding")
    jobs = {j["job_id"]: j for j in plan["jobs"]}
    require(request["job_id"] in jobs, "unknown review job")
    assessment = request["assessment"]
    require(set(assessment) == {"reviewer", "reviewer_origin", "answer_verdict", "reason"}, "assessment fields")
    require(assessment["reviewer_origin"] in ("human", "author_control"), "reviewer origin")
    require((assessment["reviewer_origin"] == "author_control") == (b["execution_kind"] == "authored_control"), "review origin mismatch")
    require(assessment["answer_verdict"] in ("correct", "incorrect", "partial", "unjudgeable"), "answer verdict")
    require(all(type(assessment[k]) is str and 0 < len(assessment[k].strip()) <= 4096 for k in ("reviewer", "reason")), "reviewer/reason required")
    job = jobs[request["job_id"]]
    with lease(root / "ranks" / rank_key(job["profile"], job["rank"]) / "rank-lock.sqlite3"):
        row = inspect_job(root, plan, job)
        require(row["state"] == "accepted" and row["candidate_sha256"] == request["candidate_sha256"]
                and row["packet_sha256"] == request["packet_sha256"], "review candidate/packet binding")
        folder = root / "jobs" / job["job_id"]
        aid = row["attempts"][row["selected_attempt"] - 1]["attempt_id"]
        from workspace_asr_v1 import ASRWorkspace
        # Reject malformed coverage before reserving the immutable review request.
        # Semantic correctness remains the explicit reviewer's responsibility.
        with ASRWorkspace(folder / "workspace") as app:
            answer = json.loads(base64.b64decode(app.read_attempt(aid)["candidate_body_base64"]))
        claims = request["claim_reviews"]
        require(type(claims) is list and all(type(c) is dict and set(c) == {"claim_index", "verdict", "reason"} for c in claims), "review coverage")
        require(all(type(c["claim_index"]) is int and c["verdict"] in ("supported", "partial", "unsupported", "unknown")
                    and type(c["reason"]) is str and 0 < len(c["reason"].encode("utf-8")) <= 4096 for c in claims), "invalid claim review")
        require(sorted(c["claim_index"] for c in claims) == list(range(len(answer["claims"]))), "review coverage")
        require(request["no_claims_reason"] is None if claims else
                type(request["no_claims_reason"]) is str and 0 < len(request["no_claims_reason"].encode("utf-8")) <= 4096, "no-claims reason")
        (folder / "review").mkdir(exist_ok=True)
        same_file(folder / "review/request.json", request)
        with ASRWorkspace(folder / "workspace", writable=True) as app:
            receipt = app.review(aid, request["candidate_sha256"], 0, request["claim_reviews"],
                                 request["no_claims_reason"], "review-selected")
        with ASRWorkspace(folder / "workspace") as app:
            require(app.operation("review-selected") == receipt, "reopened review receipt differs")
            current = app.read_attempt(aid)["review"]
            require(current["review_id"] == receipt["result"]["review_id"], "review head differs")
        same_file(folder / "review/receipt.json", receipt)
        return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "root", "request"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    print(canonical(review_job(args.plan, args.root, read(args.request))).decode())
