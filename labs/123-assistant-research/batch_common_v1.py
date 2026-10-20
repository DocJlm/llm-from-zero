"""Frozen batch identities and locks; no model invocation or evaluation references here."""
from contextlib import contextmanager
from pathlib import Path
import socket
import sqlite3
import sys

from common_v1 import LAB, ROOT, canonical, checked_imports, identity, read, require, sha
from bounded_process_v1 import durable_write, observe_owner


@contextmanager
def lease(path, *, timeout=0):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=timeout)
    try:
        con.execute("BEGIN EXCLUSIVE")
        yield
    finally:
        con.rollback()
        con.close()


def same_file(path, value):
    path = Path(path)
    if path.exists():
        require(read(path) == value, "immutable request mismatch: " + str(path))
    else:
        durable_write(path, value)


def load_plan(path):
    plan = read(path)
    require(plan["schema"] == "lab123-research-plan-v2", "batch requires v2 source freeze")
    body = {k: v for k, v in plan.items() if k != "plan_sha256"}
    require(sha(canonical(body)) == plan["plan_sha256"], "plan digest")
    parent = read(ROOT / plan["parent_plan"]["path"])
    require(identity(ROOT / plan["parent_plan"]["path"]) == plan["parent_plan"], "parent plan changed")
    for key in ("protocol", "jobs", "inputs", "bindings"):
        require(plan[key] == parent[key], "scientific conditions changed: " + key)
    require(len(plan["jobs"]) == len({j["job_id"] for j in plan["jobs"]}) == 936, "job matrix")
    for entry in plan["execution_sources"] + list(plan["bindings"].values()):
        require(identity(ROOT / entry["path"]) == entry, "frozen source changed: " + entry["path"])
    checked_imports()
    return plan


def rank_key(profile, rank):
    return profile + "-rank-" + str(rank)


def rank_jobs(plan, profile, rank):
    profiles = {p["id"]: p for p in plan["protocol"]["profiles"]}
    require(profile in profiles and type(rank) is int and 0 <= rank < profiles[profile]["world_size"], "unknown profile/rank")
    return [j for j in plan["jobs"] if j["profile"] == profile and j["rank"] == rank]


def binding(plan, model_dir, origin, python=None):
    require(origin in ("local_model", "authored_control"), "invalid batch origin")
    return dict(schema="lab123-batch-binding-v1", plan_sha256=plan["plan_sha256"],
                execution_kind=origin, model_dir=str(Path(model_dir).resolve()),
                python=str(Path(python or sys.executable).resolve()), host=socket.gethostname())


def open_batch(root, plan, model_dir, origin="local_model", python=None):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    # Only immutable root setup may wait briefly. Rank writers/collectors stay nonblocking.
    with lease(root / "bootstrap-lock.sqlite3", timeout=5):
        same_file(root / "binding.json", binding(plan, model_dir, origin, python))
    return root


def validate_root(root, plan):
    root = Path(root).resolve()
    b = read(root / "binding.json")
    require(b["plan_sha256"] == plan["plan_sha256"], "batch plan mismatch")
    require(b["execution_kind"] in ("local_model", "authored_control"), "batch origin")
    expected = {j["job_id"]: j for j in plan["jobs"]}
    if (root / "jobs").exists():
        for folder in (root / "jobs").iterdir():
            require(folder.is_dir() and folder.name in expected, "unknown/duplicate job folder")
            require(folder.resolve().parent == (root / "jobs").resolve() and not folder.is_symlink(), "job path escape")
            # job.json is read only under that job's rank lease (inspect_job/initialize_job).
            # A different rank may currently be creating it.
    return b


def process_status(attempt_folder):
    folder = Path(attempt_folder) / "execution/launch"
    if not folder.exists():
        return {"state": "not_launched", "tree_stopped_confirmed": False}
    observed = observe_owner(folder)
    return observed.get("receipt", observed)


def classify(model, process):
    """A terminal DB result does not authorize another writer while the child tree is live."""
    state = model.get("state", "model_not_started")
    if process.get("tree_stopped_confirmed") is not True:
        return {"state": "pending_process", "retry": False, "reason": process.get("state", process.get("status"))}
    if model.get("visibility") in ("redacted", "historical"):
        return {"state": "failed", "retry": False, "reason": "source_forbidden_or_stale"}
    if state == "candidate_passed":
        return {"state": "accepted", "retry": False, "reason": "mechanical_only"}
    report = (model.get("result") or {}).get("report", {})
    code = report.get("error", {}).get("code")
    if state in ("candidate_rejected", "output_not_accepted"):
        return {"state": "failed", "retry": False, "reason": "format_or_citation_rejected"}
    # A known permanent failure wins over a later controller timeout during cleanup.
    if code and code != "confirmed_process_end_without_result":
        return {"state": "failed", "retry": False, "reason": code}
    if process.get("status") == "timed_out":
        return {"state": "failed", "retry": True, "reason": "timed_out"}
    if report.get("termination") == "abandoned":
        return {"state": "failed", "retry": True, "reason": "interrupted_abandoned"}
    if state == "model_not_started":
        return {"state": "failed", "retry": True, "reason": "process_failed_before_result"}
    return {"state": "pending_reconciliation" if state == "started_result_missing" else "failed",
            "retry": False, "reason": state}


def append_event(folder, value):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    durable_write(folder / f"{len(list(folder.glob('*.json'))) + 1:06d}.json", value)
