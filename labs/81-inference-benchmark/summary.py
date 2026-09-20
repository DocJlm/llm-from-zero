"""Read one existing Lab81 attempt; never launch a process or send a request.

R7 p50/p95 describe the stated small sample only. Unknown values stay null.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

ROUND_SPECS = (("R01", "A", 1), ("R02", "B", 2), ("R03", "B", 2), ("R04", "A", 1))


def load(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("expected a JSON object")
        return value, None
    except (OSError, UnicodeError, ValueError) as exc:
        return None, f"{Path(path).name}: {type(exc).__name__}: {exc}"


def finite_nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def r7(values, probability):
    if not 0 <= probability <= 1:
        raise ValueError("probability must be between 0 and 1")
    if not all(finite_nonnegative(x) for x in values):
        raise ValueError("latencies must be finite nonnegative numbers, not bool")
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (position - lower) * (ordered[upper] - ordered[lower])


def distribution(values):
    return {"n": len(values), "p50_seconds": r7(values, 0.5),
            "p95_seconds": r7(values, 0.95), "method": "R7 linear interpolation"}


def checked_plan(plan):
    expected_rounds = [{"id": r, "condition": a, "concurrency": c, "path": f"{r}-{a}-C{c}"}
                       for r, a, c in ROUND_SPECS]
    expected_tasks = [{"id": f"{r}/Q{i:02d}", "round_id": r, "question_id": f"Q{i:02d}",
                       "path": f"{r}-{a}-C{c}/Q{i:02d}"}
                      for r, a, c in ROUND_SPECS for i in range(1, 7)]
    if (plan.get("schema_version") != 1 or plan.get("planned_attempts") != 24
            or plan.get("rounds") != expected_rounds or plan.get("tasks") != expected_tasks):
        raise ValueError("plan must contain the exact fixed 4-round, 24-task Lab81 plan")
    return expected_rounds, expected_tasks


def grade_rows(document, task_ids):
    rows = document.get("rows") if isinstance(document, dict) else None
    if (not isinstance(rows, list) or len(rows) != 24
            or not all(isinstance(x, dict) for x in rows)
            or Counter(x.get("task_id") for x in rows) != Counter(task_ids)):
        return {}, "grades.json must contain each of the 24 task IDs exactly once"
    return {x["task_id"]: x for x in rows}, None


def grade_state(row):
    if row is None:
        return "invalid", "missing or invalid grade rows"
    state, criteria = row.get("review_state"), row.get("criteria")
    quality = row.get("quality_pass")
    if not isinstance(criteria, list) or len(criteria) != 3:
        return "invalid", "grade needs exactly three criteria"
    if state == "unreviewed" and quality is None and criteria == [None, None, None]:
        return state, None
    if state not in ("pass", "fail", "unscorable"):
        return "invalid", "unknown review_state"
    if not all(isinstance(row.get(k), str) and row[k].strip()
               for k in ("reason", "reviewer", "reviewed_utc")):
        return "invalid", "reviewed rows need reason, reviewer and reviewed_utc"
    if state == "unscorable":
        return (state, None) if quality is None and criteria == [None, None, None] else (
            "invalid", "unscorable keeps criteria and quality_pass null")
    if not all(type(x) is bool for x in criteria):
        return "invalid", "pass/fail criteria must be three booleans"
    if state == "pass" and quality is True and all(criteria):
        return state, None
    # A response can satisfy the three points and add a substantive contradiction.
    # The required reason explains that veto; do not falsify a satisfied criterion.
    if state == "fail" and quality is False:
        return state, None
    return "invalid", "grade state, criteria and quality_pass disagree"


def task_record(attempt, task, grade):
    directory = attempt / task["path"]
    outer, outer_error = load(directory / "outer-result.json")
    inner, inner_error = load(directory / "client/result.json")
    payload, payload_error = load(directory / "payload.json")
    actual, actual_error = load(directory / "client/request.json")
    issues = [x for x in (outer_error, inner_error, payload_error, actual_error) if x]
    outer, inner = outer or {}, inner or {}
    outer_default = "outer_record_invalid" if (directory / "outer-result.json").exists() else "outer_record_missing"
    inner_default = "inner_result_invalid" if (directory / "client/result.json").exists() else "inner_result_missing"
    outer_state = outer.get("state", outer_default)
    inner_state = inner.get("status", inner_default)
    if not isinstance(outer_state, str) or not outer_state:
        outer_state = "outer_record_invalid"
        issues.append("outer state must be a nonempty string")
    if not isinstance(inner_state, str) or not inner_state:
        inner_state = "inner_result_invalid"
        issues.append("inner status must be a nonempty string")
    outer_identity_ok = outer.get("task_id") == task["id"]
    if not outer_identity_ok:
        issues.append("outer task_id missing or differs from the planned task")
    started_consistent = (
        (outer_state in ("child_exited", "child_timeout") and outer.get("child_started") is True)
        or (outer_state in ("cancelled_before_start", "not_started_after_interrupt")
            and outer.get("child_started") is False)
        or (outer_state == "subprocess_error" and outer.get("child_started") is None))
    if not started_consistent:
        issues.append("outer state and child_started inconsistent or terminal state unknown")
    expected = None
    if payload is not None:
        expected = dict(payload, stream=True, stream_options={"include_usage": True})
    request_matches = expected is not None and actual == expected
    if not request_matches:
        issues.append("actual client request missing or differs from planned stream override")
    inner_identity_matches = False
    if not inner_error:
        data = (directory / "client/result.json").read_bytes()
        observed = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        inner_identity_matches = outer.get("inner_result_identity") == observed
        if not inner_identity_matches:
            issues.append("inner result differs from its outer identity or identity is missing")
    reason = inner.get("finish_reason")
    complete = (outer_identity_ok and started_consistent
                and outer_state == "child_exited" and type(outer.get("exit_code")) is int
                and outer["exit_code"] == 0 and inner_identity_matches and request_matches
                and inner_state in ("completed_stop", "completed_length")
                and inner_state == "completed_" + str(reason)
                and type(inner.get("http_status")) is int and inner["http_status"] == 200
                and inner.get("done") is True and inner.get("error") is None
                and isinstance(inner.get("response_id"), str) and bool(inner["response_id"])
                and inner.get("model") == "llm0-qwen3-06b"
                and isinstance(inner.get("text"), str))
    classified = outer_identity_ok and started_consistent
    if outer_state == "child_exited":
        classified = (classified and type(outer.get("exit_code")) is int
                      and inner_identity_matches and request_matches and inner_state in
                      ("completed_stop", "completed_length", "http_error", "server_error",
                       "client_error", "client_stopped", "client_interrupted", "incomplete"))
    elif outer.get("exit_code") is not None:
        classified = False
    review_state, grade_error = grade_state(grade)
    if grade_error:
        issues.append(grade_error)
    timings = {name: inner.get(name) for name in
               ("client_headers_seconds", "client_first_content_seconds", "client_elapsed_seconds")}
    timings.update({name: outer.get(name) for name in
                    ("queue_seconds", "child_outer_seconds", "task_total_seconds")})
    valid_timings = {}
    timing_issues = {}
    for key, value in timings.items():
        if finite_nonnegative(value):
            valid_timings[key] = value
        else:
            valid_timings[key] = None
            timing_issues[key] = "missing" if value is None else "not finite/nonnegative numeric"
    return {"id": task["id"], "round_id": task["round_id"], "question_id": task["question_id"],
            "path": task["path"], "outer_state": outer_state, "inner_state": inner_state,
            "terminal_classification_known": bool(classified),
            "local_child_started": outer.get("child_started"),
            "http_status_observed": inner.get("http_status"),
            "request_id_sent_label": inner.get("request_id_sent"),
            "server_arrival_time": None, "server_cleanup_observed": False,
            "finish_reason": reason, "protocol_complete": bool(complete),
            "review_state": review_state, "quality_pass": True if review_state == "pass" else
            (False if review_state == "fail" else None),
            "effective_pass_known": bool(complete and review_state == "pass"),
            "answer_text": inner.get("text"), "grade": grade,
            "timings": valid_timings, "timing_missing_reasons": timing_issues, "issues": issues}


def round_record(attempt, info, tasks):
    finished, error = load(attempt / info["path"] / "round-finish.json")
    finished = finished or {}
    duration = finished.get("duration_seconds")
    finish_valid = (finite_nonnegative(duration) and duration > 0
                    and finished.get("round_id") == info["id"]
                    and finished.get("state") in ("finished", "interrupted"))
    if not finish_valid:
        duration = None
    completed = [x for x in tasks if x["protocol_complete"]]
    reviews = Counter(x["review_state"] for x in tasks)
    graded = reviews["pass"] + reviews["fail"]
    pending = reviews["unreviewed"] + reviews["invalid"]
    known_effective = sum(x["effective_pass_known"] for x in tasks)
    unknown_terminal = [x["id"] for x in tasks if not x["terminal_classification_known"]]
    final_ready = not pending and finish_valid and not unknown_terminal
    effective = known_effective if final_ready else None
    first = [x["timings"]["client_first_content_seconds"] for x in completed
             if x["timings"]["client_first_content_seconds"] is not None]
    elapsed = [x["timings"]["client_elapsed_seconds"] for x in completed
               if x["timings"]["client_elapsed_seconds"] is not None]
    missing_first = [{"id": x["id"], "reason": x["timing_missing_reasons"]["client_first_content_seconds"]}
                     for x in completed if x["timings"]["client_first_content_seconds"] is None]
    return {**info, "planned": 6, "round_state": finished.get("state", "finish_record_missing"),
            "round_record_error": error, "duration_seconds": duration,
            "protocol_completed": len(completed), "protocol_not_confirmed_complete": 6 - len(completed),
            "not_confirmed_note": "Includes failures, cancellations, unstarted and unknown items; not a server failure count.",
            "protocol_completion_rate": len(completed) / 6,
            "outer_states": dict(Counter(x["outer_state"] for x in tasks)),
            "inner_states": dict(Counter(x["inner_state"] for x in tasks)),
            "local_child_started_true": sum(x["local_child_started"] is True for x in tasks),
            "local_child_started_unknown": sum(x["local_child_started"] is None for x in tasks),
            "grade_counts": {k: reviews[k] for k in ("pass", "fail", "unscorable", "unreviewed", "invalid")},
            "graded_pass_or_fail": graded, "graded_coverage_of_planned": graded / 6,
            "quality_pass_rate_among_graded": reviews["pass"] / graded if graded else None,
            "known_effective_passes": known_effective, "effective_passes_final": effective,
            "effective_final_ready": final_ready, "terminal_classification_unknown": unknown_terminal,
            "round_finish_valid": finish_valid,
            "effective_rate_of_planned_final": effective / 6 if effective is not None else None,
            "protocol_requests_per_second": len(completed) / duration if duration else None,
            "effective_requests_per_second_final": effective / duration
            if effective is not None and duration else None,
            "protocol_complete_inner_elapsed": distribution(elapsed),
            "protocol_complete_inner_elapsed_missing": len(completed) - len(elapsed),
            "protocol_complete_first_content": distribution(first),
            "first_content_missing_within_protocol_complete": missing_first,
            "outer_observed_durations_by_state": {
                state: distribution([x["timings"]["child_outer_seconds"] for x in tasks
                                     if x["outer_state"] == state and x["timings"]["child_outer_seconds"] is not None])
                for state in sorted({x["outer_state"] for x in tasks})},
            "note": "Outer timeout durations are observations until termination, not completed response latencies."}


def summarize(attempt):
    attempt = Path(attempt).resolve()
    plan, error = load(attempt / "plan.json")
    if error:
        raise ValueError(error)
    rounds, planned = checked_plan(plan)
    grades, grade_load_error = load(attempt / "grades.json")
    grade_map, grade_schema_error = grade_rows(grades, [x["id"] for x in planned])
    tasks = [task_record(attempt, item, grade_map.get(item["id"])) for item in planned]
    return {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
            "attempt": str(attempt), "plan_sha256": hashlib.sha256((attempt / "plan.json").read_bytes()).hexdigest(),
            "planned_attempts": 24, "protocol_completed": sum(x["protocol_complete"] for x in tasks),
            "grade_errors": [x for x in (grade_load_error, grade_schema_error) if x],
            "rounds": [round_record(attempt, r, [x for x in tasks if x["round_id"] == r["id"]]) for r in rounds],
            "tasks": tasks,
            "limits": ["No requests or subprocesses are run by this reader.",
                       "Warmup=0 does not establish cold caches.",
                       "No pooled p95, token throughput, TPOT or ITL is calculated.",
                       "Six observations per round do not establish a stable tail-latency estimate.",
                       "Subprocess call times do not establish OS process-start or server-arrival times."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", dest="attempt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise FileExistsError(f"refusing existing output: {args.out}")
        report = summarize(args.attempt)
        text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with args.out.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Lab81 summary stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
