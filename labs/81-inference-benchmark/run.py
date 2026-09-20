"""Run the fixed Lab81 plan using Lab80 CLI: 24 attempts, no retries.

Python 3.12 standard library. This module does nothing on import.
The 60-second subprocess wait timeout is not an exact wall-clock deadline.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLIENT = ROOT / "labs/80-model-service/client.py"
BASE_REQUEST = ROOT / "labs/80-model-service/request.json"
ROUNDS = (("R01", "A", 1), ("R02", "B", 2), ("R03", "B", 2), ("R04", "A", 1))
QUESTION_IDS = [f"Q{i:02d}" for i in range(1, 7)]
WAIT_TIMEOUT = 60
SOCKET_TIMEOUT = 30


def utc():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_new(path, value):
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with Path(path).open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def identity(path):
    data = Path(path).read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def inputs():
    cases = read_json(HERE / "cases.json")["cases"]
    if not isinstance(cases, list) or [x.get("id") for x in cases] != QUESTION_IDS:
        raise ValueError("cases must contain Q01..Q06 in order")
    for case in cases:
        if (not isinstance(case.get("question"), str) or not case["question"]
                or not isinstance(case.get("criteria"), list) or len(case["criteria"]) != 3
                or not all(isinstance(x, str) and x for x in case["criteria"])):
            raise ValueError("each question needs text and three criteria")
    base = read_json(BASE_REQUEST)
    settings = {"model": "llm0-qwen3-06b", "n": 1, "max_completion_tokens": 128,
                "temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0,
                "presence_penalty": 1.5, "repetition_penalty": 1.0,
                "chat_template_kwargs": {"enable_thinking": False}, "stream": False}
    if set(base) != set(settings) | {"messages"} or any(base[k] != v for k, v in settings.items()):
        raise ValueError("Lab80 settings changed; review the experiment before running")
    messages = base["messages"]
    if (not isinstance(messages, list) or len(messages) != 2
            or messages[0] != {"role": "system", "content": "你是一名中文学习助手。"}
            or not isinstance(messages[1], dict) or messages[1].get("role") != "user"
            or set(messages[1]) != {"role", "content"}):
        raise ValueError("expected the Lab80 system + user message structure")
    return cases, base


def prepare(out, environment):
    """Freeze all 24 planned rows before any executor or subprocess is created."""
    out = Path(out).resolve()
    context = read_json(environment)
    if not isinstance(context, dict) or not context:
        raise ValueError("environment must be a nonempty JSON object")
    cases, base = inputs()
    sources = {str(p.relative_to(ROOT)): identity(p)
               for p in (CLIENT, BASE_REQUEST, HERE / "cases.json", HERE / "run.py", HERE / "summary.py")}
    plan = {"schema_version": 1, "created_utc": utc(), "planned_attempts": 24,
            "python_executable": sys.executable, "python_version": sys.version,
            "sources": sources, "environment_input": identity(environment),
            "warmup_requests": 0, "automatic_retries": 0,
            "socket_operation_timeout_seconds": SOCKET_TIMEOUT,
            "subprocess_wait_timeout_seconds": WAIT_TIMEOUT,
            "stream_cli_override": {"stream": True, "stream_options": {"include_usage": True}},
            "cache_state": "not established by this runner; see environment.json",
            "rounds": [], "tasks": []}
    grades = []
    for round_id, condition, concurrency in ROUNDS:
        round_path = f"{round_id}-{condition}-C{concurrency}"
        plan["rounds"].append({"id": round_id, "condition": condition,
                               "concurrency": concurrency, "path": round_path})
        for case in cases:
            task_id = f"{round_id}/{case['id']}"
            plan["tasks"].append({"id": task_id, "round_id": round_id,
                                  "question_id": case["id"], "path": f"{round_path}/{case['id']}"})
            grades.append({"task_id": task_id, "review_state": "unreviewed",
                           "criteria": [None, None, None], "quality_pass": None,
                           "reason": "", "reviewer": "", "reviewed_utc": None})
    # The whole attempt is exclusive. Lab80, not this runner, creates client/.
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "plan.json", plan)
    write_new(out / "environment.json", context)
    write_new(out / "cases.json", {"schema_version": 1, "cases": cases})
    write_new(out / "grades.json", {"schema_version": 1, "rows": grades})
    by_question = {x["id"]: x for x in cases}
    for task in plan["tasks"]:
        directory = out / task["path"]
        directory.mkdir(parents=True, exist_ok=False)
        payload = json.loads(json.dumps(base))
        payload["messages"][1]["content"] = by_question[task["question_id"]]["question"]
        write_new(directory / "payload.json", payload)
    return out, plan


def idle_record(out, task, state, detail=None):
    path = out / task["path"] / "outer-result.json"
    if not path.exists():
        write_new(path, {"task_id": task["id"], "state": state,
                         "recorded_utc": utc(), "child_started": False if state in
                         ("cancelled_before_start", "not_started_after_interrupt") else None,
                         "exit_code": None, "detail": detail,
                         "server_cleanup_observed": False})


def run_one(out, task, submitted, origin, stop):
    directory = out / task["path"]
    worker_started = time.perf_counter()
    if stop.is_set():
        idle_record(out, task, "cancelled_before_start")
        return
    argv = [sys.executable, "-B", "-X", "utf8", str(CLIENT),
            "--request", str(directory / "payload.json"), "--out", str(directory / "client"),
            "--port", "8000", "--timeout", str(SOCKET_TIMEOUT), "--stream"]
    write_new(directory / "launch.json", {
        "task_id": task["id"], "prepared_utc": utc(), "argv": argv,
        "submitted_offset_seconds": submitted - origin,
        "worker_started_offset_seconds": worker_started - origin,
        "note": "Prepared before subprocess.run; this file alone does not prove POST delivery."})
    state, exit_code, child_started, detail = "cancelled_before_start", None, False, None
    call_started = call_returned = None
    with (directory / "stdout.log").open("xb") as stdout, (directory / "stderr.log").open("xb") as stderr:
        if not stop.is_set():
            call_started = time.perf_counter()
            try:
                result = subprocess.run(argv, stdout=stdout, stderr=stderr, cwd=ROOT,
                                        shell=False, check=False, timeout=WAIT_TIMEOUT)
                state, exit_code, child_started = "child_exited", result.returncode, True
            except subprocess.TimeoutExpired as exc:
                state, child_started, detail = "child_timeout", True, str(exc)
            except OSError as exc:
                # Do not infer whether a child briefly existed from an OSError alone.
                state, child_started, detail = "subprocess_error", None, repr(exc)
            finally:
                call_returned = time.perf_counter()
    terminal = time.perf_counter()
    inner = directory / "client/result.json"
    write_new(directory / "outer-result.json", {
        "task_id": task["id"], "state": state, "recorded_utc": utc(),
        "child_started": child_started, "exit_code": exit_code, "detail": detail,
        "submitted_offset_seconds": submitted - origin,
        "worker_started_offset_seconds": worker_started - origin,
        "subprocess_call_offset_seconds": None if call_started is None else call_started - origin,
        "subprocess_return_offset_seconds": None if call_returned is None else call_returned - origin,
        "terminal_offset_seconds": terminal - origin,
        "queue_seconds": worker_started - submitted,
        "worker_setup_seconds": None if call_started is None else call_started - worker_started,
        "child_outer_seconds": None if call_started is None else call_returned - call_started,
        "task_total_seconds": terminal - submitted,
        "subprocess_wait_timeout_seconds": WAIT_TIMEOUT,
        "inner_result_identity": identity(inner) if inner.is_file() else None,
        "server_cleanup_observed": False})


def run_round(out, plan, round_info, stop):
    tasks = [x for x in plan["tasks"] if x["round_id"] == round_info["id"]]
    pool = ThreadPoolExecutor(max_workers=round_info["concurrency"])
    futures = {}
    submission_attempted = set()
    origin = time.perf_counter()
    write_new(out / round_info["path"] / "round-start.json", {
        "round_id": round_info["id"], "started_utc": utc(),
        "planned_tasks": [x["id"] for x in tasks], "concurrency": round_info["concurrency"]})
    try:
        for task in tasks:
            if stop.is_set():
                break
            submitted = time.perf_counter()
            # An interrupt can occur after submit accepts work but before assignment.
            submission_attempted.add(task["id"])
            futures[task["id"]] = pool.submit(run_one, out, task, submitted, origin, stop)
        for future in as_completed(futures.values()):
            # Retrieve exceptions after shutdown so one failed worker cannot hide the others.
            if stop.is_set():
                break
    except KeyboardInterrupt:
        stop.set()
    finally:
        if stop.is_set():
            for future in futures.values():
                future.cancel()
        pool.shutdown(wait=True, cancel_futures=stop.is_set())
    for task in tasks:
        future = futures.get(task["id"])
        if future is None:
            idle_record(out, task, "outer_record_missing" if task["id"] in submission_attempted
                        else "not_started_after_interrupt")
        elif future.cancelled():
            idle_record(out, task, "cancelled_before_start")
        else:
            try:
                future.result()
            except Exception as exc:
                idle_record(out, task, "worker_error", repr(exc))
    duration = time.perf_counter() - origin
    write_new(out / round_info["path"] / "round-finish.json", {
        "round_id": round_info["id"], "finished_utc": utc(), "duration_seconds": duration,
        "state": "interrupted" if stop.is_set() else "finished",
        "duration_scope": "Before submission through all task terminal records and child reaping."})


def execute(out, plan):
    stop = threading.Event()
    try:
        for round_info in plan["rounds"]:
            if stop.is_set():
                break
            run_round(out, plan, round_info, stop)
    except KeyboardInterrupt:
        # Handles an interrupt between rounds; active-round shutdown is in run_round.
        stop.set()
    for task in plan["tasks"]:
        path = out / task["path"] / "outer-result.json"
        if not path.exists():
            round_info = next(x for x in plan["rounds"] if x["id"] == task["round_id"])
            round_started = (out / round_info["path"] / "round-start.json").exists()
            state = "not_started_after_interrupt" if stop.is_set() and not round_started else "outer_record_missing"
            idle_record(out, task, state)
    records = [read_json(out / x["path"] / "outer-result.json") for x in plan["tasks"]]
    clean = all(x["state"] == "child_exited" and x.get("exit_code") == 0
                and x.get("inner_result_identity") is not None for x in records)
    code = 130 if stop.is_set() else (0 if clean else 1)
    write_new(out / "run-finish.json", {"finished_utc": utc(), "exit_code": code,
                                       "interrupted": stop.is_set(), "planned_attempts": 24,
                                       "note": "Exit 0 is not an answer-quality judgement."})
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    args = parser.parse_args()
    try:
        out, plan = prepare(args.out, args.environment)
        return execute(out, plan)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Lab81 stopped: {exc}. Preserve the attempt directory; do not reuse it.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
