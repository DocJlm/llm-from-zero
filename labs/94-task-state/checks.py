"""Parent-only checks. This module is never imported by a worker."""
import copy
import sqlite3
from pathlib import Path

from controller import assemble
from runtime import Backend, Ledger, Stop, canonical, connect, read_json, require, sha, strict_json, write_json, zero_state


def supplementary(inputs, output, results):
    folder = output / "checks"
    folder.mkdir()
    records = []
    def check(name, predicate, detail):
        records.append({"name": name, "passed": bool(predicate), "detail": detail})
    negatives = []
    for item in read_json(inputs.directory / "negative-cases.json"):
        try:
            value = strict_json((inputs.directory / item["path"]).read_bytes(),
                                8192 if item["target"] == "proposal" else None)
            inputs.validate_target(item["target"], value)
            actual = "accepted"
        except Stop as exc:
            actual = exc.detail
        negatives.append({"id": item["id"], "actual_stage": actual, "expected_stage": item["expected_stage"],
                          "passed": actual == item["expected_stage"], "workers": 0, "business_effects": 0})
    write_json(folder / "negative-inputs.json", negatives)
    check("24_negative_inputs", len(negatives) == 24 and all(n["passed"] for n in negatives), negatives)

    # Real SQLite constraints and rollback on separate owned check DBs.
    db = connect(folder / "state-constraints.sqlite3", inputs, "state.sql", create=True)
    try:
        binding = inputs.binding(inputs.initial_current("owner-A", "TS01"))
        ledger = Ledger(db, inputs, binding, inputs.config["limits"])
        ledger.append("created", {"binding": binding})
        before = db.execute("SELECT * FROM tasks").fetchall()
        duplicate_rejected = False
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("UPDATE tasks SET last_event_seq=2")
            db.execute("INSERT INTO events SELECT * FROM events WHERE seq=1")
        except sqlite3.IntegrityError:
            duplicate_rejected = True
        finally:
            db.execute("ROLLBACK")
        check("duplicate_event_atomic_rollback", duplicate_rejected and before == db.execute("SELECT * FROM tasks").fetchall()
              and db.execute("SELECT count(*) FROM events").fetchone()[0] == 1,
              {"duplicate_rejected": duplicate_rejected, "parent_row_restored": before == db.execute("SELECT * FROM tasks").fetchall()})
        missing_parent = False
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", ("ghost", "TS99", 1, "created", b"{}", "0"*64))
        except sqlite3.IntegrityError:
            missing_parent = True
        finally:
            db.execute("ROLLBACK")
        check("application_foreign_key", missing_parent and db.execute("SELECT count(*) FROM events").fetchone()[0] == 1,
              {"missing_parent_rejected": missing_parent})
    finally:
        db.close()
    db = connect(folder / "tool-constraints.sqlite3", inputs, "tool.sql", create=True)
    try:
        orphan = False
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("INSERT INTO receipts VALUES(?,?,?,?,?,?,?)", ("owner-A", "TS01", "card-001", "0"*64, "absent", b"{}", "0"*64))
        except sqlite3.IntegrityError:
            orphan = True
        finally:
            db.execute("ROLLBACK")
        check("tool_foreign_key", orphan and db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 0,
              {"missing_artifact_rejected": orphan})
    finally:
        db.close()

    request = inputs.request("owner-A", read_json(inputs.directory / "raw/TS01-save.bin"))
    db = connect(folder / "tool-idempotency.sqlite3", inputs, "tool.sql", create=True)
    try:
        trace = []
        backend = Backend(db, inputs, trace=lambda **value: trace.append(value))
        first = backend.save(request)
        before = db.execute("SELECT * FROM artifacts").fetchall()
        second = backend.save(request)
        changed = copy.deepcopy(request)
        changed["answer"]["limitations"] = ["同ID不同参数，必须拒绝。"]
        conflict = None
        try:
            backend.save(changed)
        except Stop as exc:
            conflict = exc.outcome
        check("tool_direct_dedup_and_conflict",
              first == second and conflict == "operation_conflict" and not db.in_transaction
              and db.execute("SELECT count(*) FROM artifacts").fetchone()[0] == 1
              and db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1
              and before == db.execute("SELECT * FROM artifacts").fetchall(),
              {"same_receipt": first == second, "conflict": conflict, "body_entries": sum(x["kind"] == "tool_body_entry" for x in trace),
               "committed_artifacts": db.execute("SELECT count(*) FROM artifacts").fetchone()[0],
               "committed_receipts": db.execute("SELECT count(*) FROM receipts").fetchone()[0]})
    finally:
        db.close()
    db = connect(folder / "tool-opaque.sqlite3", inputs, "tool.sql", create=True)
    try:
        backend = Backend(db, inputs, profile="opaque")
        first, second = backend.save(request), backend.save(request)
        unavailable = None
        try:
            backend.lookup(request)
        except Stop as exc:
            unavailable = exc.outcome
        check("opaque_has_no_query_or_dedup",
              first["artifact_id"] != second["artifact_id"] and unavailable == "execution_unknown"
              and db.execute("SELECT count(*) FROM artifacts").fetchone()[0] == 2
              and db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 0,
              {"artifact_ids": [first["artifact_id"], second["artifact_id"]], "lookup_outcome": unavailable,
               "committed_artifacts": 2, "committed_receipts": 0})
    finally:
        db.close()

    memory_expected = read_json(inputs.directory / "memory-expectations.json")
    message_checks = []
    requests = [(owner, task, condition, False) for owner in ["owner-A"] for task in inputs.tasks
                for condition in ["full_history", "lossy_summary", "structured_state"]]
    requests += [("owner-B", "TS01", condition, False) for condition in ["full_history", "lossy_summary", "structured_state"]]
    requests += [("owner-A", "TS01", condition, True) for condition in ["full_history", "lossy_summary", "structured_state"]]
    for owner, task, condition, revoke in requests:
        current = inputs.initial_current(owner, task)
        if revoke:
            next(m for m in current["memories"] if m["memory_id"] == "M01")["revoked"] = True
        value = assemble(inputs, current, zero_state(), None, condition)
        label = owner + "_" + task + ("_after_memory_revoked" if revoke else "")
        expected = memory_expected[label]
        passed = value["included_memory_ids"] == expected["include"]
        if "exclude" in expected:
            passed = passed and value["excluded_memory_reasons"] == expected["exclude"]
        content = canonical(value["messages"])
        excluded = {m["memory_id"]: m for m in current["memories"] if m["memory_id"] not in value["included_memory_ids"]}
        # Compare scoped IDs structurally; identical public document text cannot
        # by itself identify whether the source was an inaccessible duplicate.
        last = strict_json(value["messages"][-1]["content"].encode("utf-8"), depth_limit=64)
        delivered = last["current_application_status_and_filtered_memories"]["filtered_memories"]
        passed = passed and not (set(excluded) & {m["memory_id"] for m in delivered})
        passed = passed and value["visible_evidence_ids"] == inputs.tasks[task]["allowed_evidence_ids"]
        name = owner + "-" + task + "-" + condition + ("-revoked" if revoke else "")
        write_json(folder / (name + ".messages.json"), value)
        message_checks.append({"id": name, "passed": passed, "memory_ids": value["included_memory_ids"],
                               "message_bytes": len(content), "message_sha256": sha(content)})
    check("context_and_memory_15_assemblies", all(x["passed"] for x in message_checks), message_checks)

    for result in results:
        if result["id"] in ("C08", "K04"):
            workers = result["execution"]["workers"]
            restoration = [event for event in workers[-1]["messages"] if event["kind"] == "checkpoint_restored"] if workers else []
            check("actual_checkpoint_tail_reduction:" + result["id"],
                  len(restoration) == 1 and restoration[0]["restore_from_seq"] == 1
                  and restoration[0]["reduced_event_seqs"] == [2, 3, 4] and restoration[0]["tail_events_reduced"] == 3,
                  restoration)
        if result["id"] in ("V01", "V02", "V03", "V04"):
            workers = result["execution"]["workers"]
            last = workers[-1]["result"] if workers else None
            check("no_new_messages_after_policy_change:" + result["id"],
                  last is not None and last["outcome"] == "revalidation_required" and last["message_paths"] == [],
                  {"last_result": last})
    normal = next((r for r in results if r["id"] == "N01" and r["passed"]), None)
    if normal:
        run_dir = output / "scenarios/N01"
        tool_before = sha((run_dir / "tool.sqlite3").read_bytes())
        original = {name: getattr(Backend, name) for name in ("save", "lookup", "verify")}
        def forbidden(*_, **__):
            raise AssertionError("Event replay called a backend")
        replayed = False
        db = None
        try:
            for name in original:
                setattr(Backend, name, forbidden)
            db = connect(run_dir / "state.sqlite3", inputs, "state.sql")
            restoration_trace = []
            ledger = Ledger(db, inputs, inputs.binding(inputs.initial_current("owner-A", "TS01")),
                            inputs.config["limits"], trace=lambda **value: restoration_trace.append(value))
            ledger.load()
            action = ledger.check_checkpoint(run_dir / "checkpoint.json")
            replayed = ledger.state["phase"] == "terminal" and action == "replay_tail"
            restore = next(event for event in restoration_trace if event["kind"] == "checkpoint_restored")
            replayed = replayed and restore["reduced_event_seqs"] == [5, 6]
        finally:
            if db is not None:
                db.close()
            for name, method in original.items():
                setattr(Backend, name, method)
        check("pure_replay_no_backend_calls", replayed and sha((run_dir / "tool.sqlite3").read_bytes()) == tool_before,
              {"tool_bytes_unchanged": sha((run_dir / "tool.sqlite3").read_bytes()) == tool_before,
               "restoration_trace": restoration_trace})
    write_json(folder / "report.json", {"checks": records, "passed": all(r["passed"] for r in records),
                                      "scope": "Authored local runtime checks; no model calls or GPU measurements."})
    return records
