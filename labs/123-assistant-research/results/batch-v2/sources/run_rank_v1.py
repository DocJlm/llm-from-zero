"""Serial rank runner: immutable jobs, two reserved attempts maximum, explicit saves."""
import argparse
from pathlib import Path
import time

from common_v1 import ROOT, canonical, read, require, sha
from batch_common_v1 import (append_event, classify, lease, load_plan, open_batch,
                             process_status, rank_jobs, rank_key, same_file, validate_root)
from controlled_model_v1 import controlled


def initialize_job(root, plan, job):
    from legacy_bridge_v1 import Runtime, obj
    from workspace_asr_v1 import ASRWorkspace
    folder = root / "jobs" / job["job_id"]
    folder.mkdir(parents=True, exist_ok=True)
    same_file(folder / "job.json", job)
    workspace = folder / "workspace"
    with Runtime(workspace, initialize=not (workspace / "app.sqlite3").exists(), writable=True) as app:
        app.create_task(obj("task_create", task_id=job["job_id"], title="Lab123固定研究任务", operation_id="create-job"))
    item = plan["inputs"][job["input_key"]]
    prepared = (ROOT / plan["bindings"]["prepared"]["path"]).parent
    with ASRWorkspace(workspace, enable=True) as app:
        app.adopt_bundle(prepared / "bundle-current", item["catalog_sha256"], 0, "adopt-job")
    return folder, workspace, item


def save_and_reopen(workspace, job, aid):
    from workspace_asr_v1 import ASRWorkspace
    request = dict(attempt_id=aid, note_id="note-" + job["job_id"], expected_note_revision=0,
                   title="固定研究候选：" + job["question_id"],
                   annotation="机械检查通过后保存；语义支持须单独审核。", operation_id="save-selected")
    with ASRWorkspace(workspace, writable=True) as app:
        # The original operation is used even if a prior save committed before the runner died.
        existing = app.operation("save-selected")
        if existing["outcome"] == "not_found":
            require(app.read_attempt(aid)["review"] is None, "initial save must be unreviewed")
        receipt = app.save_note(**request)
    with ASRWorkspace(workspace) as app:
        reopened = app.read_note(request["note_id"], receipt["result"]["revision_id"])
        require(app.operation("save-selected") == receipt, "reopened save receipt differs")
        note = reopened["note"]
        require(reopened["visibility"] == "current" and note["attempt_id"] == aid
                and note["review_snapshot"] == {"overall": "unreviewed"}, "initial saved snapshot differs")
        return {"receipt": receipt, "reopened": reopened}


def run_job(root, plan, job, *, _control_executor=None):
    """Caller must hold the rank lease. Test hook requires an authored-control root."""
    from workspace_asr_v1 import ASRWorkspace
    b = read(root / "binding.json")
    require((_control_executor is None) == (b["execution_kind"] == "local_model"), "executor origin mismatch")
    from collect_batch_v1 import inspect_job
    prior = inspect_job(root, plan, job)
    if prior["attempts"] and prior["state"] == "pending_process" and prior["attempts"][-1]["process"].get("state") != "not_launched":
        return dict(job_id=job["job_id"], state="pending_process", selected_attempt=None,
                    attempts=prior["attempts"], semantic_success=None)
    folder, workspace, item = initialize_job(root, plan, job)
    observations = []
    for number in (1, 2):
        attempt_folder = folder / ("attempt-" + str(number))
        attempt_folder.mkdir(exist_ok=True)
        with ASRWorkspace(workspace, writable=True) as app:
            receipt = app.prepare(job["job_id"], item["catalog_sha256"], item["plan"], item["derivations"], "prepare-" + str(number))
            aid = receipt["result"]["attempt_id"]
            packet = app.model_input(aid)
            require(sha(canonical(packet["model_input"])) == item["model_input_sha256"], "frozen projection changed")
        same_file(attempt_folder / "prepare.json", receipt)
        execute = _control_executor or controlled
        prior_process = process_status(attempt_folder)
        reconcile = prior_process.get("state") == "not_launched" or prior_process.get("tree_stopped_confirmed") is True
        observation = execute(workspace, aid, b["model_dir"], job["settings"], "run-" + str(number),
                              attempt_folder / "execution", reconcile_dead=reconcile, python=b["python"])
        model = observation["after"].get("model", {"state": observation["after"]["state"]})
        if model.get("run"):
            require(model["run"]["execution_kind"] == b["execution_kind"], "model origin mismatch")
        decision = classify(model, observation["process"])
        observations.append(dict(number=number, attempt_id=aid, decision=decision, observation=observation))
        if decision["state"] == "accepted":
            saved = save_and_reopen(workspace, job, aid) if job["save_requested"] else None
            result = dict(job_id=job["job_id"], state="accepted", selected_attempt=number,
                          attempts=observations, saved=saved, semantic_success=None)
            break
        if decision["state"] != "failed" or not decision["retry"] or number == 2:
            result = dict(job_id=job["job_id"], state=decision["state"], selected_attempt=None,
                          attempts=observations, retry_exhausted=number == 2 and decision["retry"], semantic_success=None)
            break
    append_event(folder / "observations", result)
    return result


def run_rank(plan_path, root, profile, rank, model_dir, max_jobs, *, _control_executor=None):
    plan = load_plan(plan_path)
    jobs = rank_jobs(plan, profile, rank)
    require(type(max_jobs) is int and max_jobs > 0, "positive explicit max-jobs required")
    origin = "authored_control" if _control_executor else "local_model"
    root = open_batch(root, plan, model_dir, origin)
    key = rank_key(profile, rank)
    with lease(root / "ranks" / key / "rank-lock.sqlite3"):
        validate_root(root, plan)
        started = time.time_ns()
        outcomes = []
        from collect_batch_v1 import inspect_job
        for job in jobs:
            existing = inspect_job(root, plan, job)
            if existing["terminal"]:
                continue
            if (root / "ranks" / key / "STOP").exists():
                break
            result = run_job(root, plan, job, _control_executor=_control_executor)
            outcomes.append({"job_id": job["job_id"], "state": result["state"]})
            last = result["attempts"][-1]["decision"]
            if last["state"].startswith("pending") or last["reason"] in (
                "model_file_missing", "model_file_digest", "device_unavailable", "bf16_unavailable"):
                break  # Avoid repeatedly paying load/preprocess costs for an unavailable environment.
            if len(outcomes) >= max_jobs:
                break
        event = dict(profile=profile, rank=rank, utc_start_ns=started, utc_end_ns=time.time_ns(),
                     outcomes=outcomes, max_jobs=max_jobs, execution_kind=origin,
                     timing_scope="this rank invocation only; not global multi-rank throughput")
        append_event(root / "ranks" / key / "invocations", event)
        return event


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "root", "profile", "model-dir"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--rank", required=True, type=int)
    parser.add_argument("--max-jobs", required=True, type=int)
    args = parser.parse_args()
    print(canonical(run_rank(args.plan, args.root, args.profile, args.rank, args.model_dir, args.max_jobs)).decode())
