"""Audit all 12 development attempts before issuing any of the 72 fixed confirmation requests."""
import argparse
import json
from pathlib import Path
import time

import collect as c
import protocol as p

PLAN = "4b232c1a7a83e867c361b2d578396151d23b05dbfd41733f8f89a90a8f1a7d2f"
DEVELOPMENT = "41331fd60d2fbf6367635f1453e023fad5c3dd55dfb3fc57d440f3f86555f043"


def check_response(row, record):
    for name in ("id", "position", "request_sha256"):
        assert record[name] == row[name]
    assert record["http"] == 200 and record["seconds"] >= 0
    assert record["response_sha256"] == p.digest(record["body"].encode("utf8"))
    body = json.loads(record["body"])
    assert body["model"] == "room-06b" and body["id_slot"] == 0
    assert body["prompt"] == row["prompt"] and body["stop"] is True
    assert body["truncated"] is False and body["timings"]["cache_n"] == 0
    assert body["tokens_evaluated"] == body["timings"]["prompt_n"] == len(row["ids"]) == row["input_tokens"]
    assert row["input_tokens"] <= c.LIMIT["input_tokens"]
    for name in ("temperature", "seed", "n_predict", "stream"):
        assert body["generation_settings"][name] == c.RULES["generation"][name]
    count = body["tokens_predicted"]
    assert count == len(body["tokens"]) == body["timings"]["predicted_n"]
    assert 0 < count <= c.LIMIT["output_tokens"]
    stop = body["stop_type"]
    assert stop == "eos" or (stop == "limit" and count == c.LIMIT["output_tokens"])
    delivered = c.delivery(body, row)
    assert record["state"] == ("delivered" if delivered else "undelivered")
    assert record["grade"] == p.score(body["content"], row["target"], row["cite"], row["cell"], delivered)
    return stop


def copies(row, record):
    content = json.loads(record.get("body", "{}")).get("content", "")
    return {name: p.score(content, row["target"], row["cite"], row["cell"], record["state"] == "delivered")
            for name in ("copy-A", "copy-B")}


def audit(root, plan):
    assert c.sha(root/"freeze.json") == PLAN and c.sha(root/"development.json") == DEVELOPMENT
    c.verify_plan(plan, plan["runtime"])
    warm = p.read(root/"development.json")
    assert warm["plan"] == PLAN and warm["phase"] == "development" and warm["development"] is None
    rows = [r for r in plan["cases"] if r["split"] == "development"]
    runs = warm["runs"]
    assert len(rows) == len(runs) == 12
    stops = {r["id"]: check_response(r, a) for r, a in zip(rows, runs, strict=True)}
    grades = copies(rows[0], runs[0])
    assert warm["identity_ok"] and list(grades.values()) == warm["identity_grades"] == [runs[0]["grade"]]*2
    assert warm["passed"] is all(a["state"] == "delivered" for a in runs)
    return dict(plan=PLAN, development=DEVELOPMENT, collector=c.sha(Path(__file__)), stops=stops,
                original_passed=warm["passed"], identity=grades, protocol_ok=True,
                keep_zero=[a["id"] for a in runs if a["state"] != "delivered"])


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("model", "engine", "output", "log"):
        parser.add_argument("--"+arg, type=Path, required=True)
    parser.add_argument("--port", type=int, default=18518)
    parser.add_argument("--expected-preflight", help="Omit to write only the preflight receipt")
    args = parser.parse_args()
    args.model = args.model.resolve(strict=True)
    args.engine = args.engine.resolve(strict=True)
    root = args.output.resolve(strict=True)
    preflight, report = root/"preflight.json", root/"confirmation.json"
    if report.exists() or args.log.exists():
        parser.error("Refuse an existing confirmation report or log directory")
    plan = p.read(root/"freeze.json")
    receipt = audit(root, plan)
    c.verify_plan(plan, c.identity(args))
    if not args.expected_preflight:
        p.save(preflight, receipt)
        print(preflight.name, c.sha(preflight))
        return
    assert c.sha(preflight) == args.expected_preflight and p.read(preflight) == receipt
    rows = [r for r in plan["cases"] if r["split"] == "confirmation"]
    assert len(rows) == 72
    args.log.mkdir(parents=True, exist_ok=False)
    started, t0 = c.now(), time.monotonic()
    runs = []
    with c.service(args, args.log) as send:
        ready = time.monotonic()-t0
        for row in rows:
            record = c.attempt(row, send)
            p.save(args.log/(row["id"]+".json"), record)
            runs.append(record)
            print(record["id"], record["state"], flush=True)
    ended, elapsed = c.now(), time.monotonic()-t0
    grades = list(copies(rows[0], runs[0]).values())
    same = grades == [runs[0]["grade"]]*2
    result = dict(phase="confirmation", plan=PLAN, development=DEVELOPMENT,
                  preflight=args.expected_preflight, collector=receipt["collector"],
                  runs=runs, identity_ok=same, identity_grades=grades,
                  passed=same and all(r["state"] == "delivered" for r in runs),
                  started=started, ended=ended, seconds=elapsed, server_ready_seconds=ready,
                  local_log_sha256=c.sha(args.log/"server.log"))
    p.save(report, result)
    print(report.name, c.sha(report), result["passed"])


if __name__ == "__main__":
    main()
