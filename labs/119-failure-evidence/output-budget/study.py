"""Freeze paired requests, collect once per position, or score saved responses offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys
from time import monotonic
from urllib.error import HTTPError

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "labs/118-controlled-comparisons/room-study"
sys.path.insert(0, str(BASE))
import collect as engine
import protocol

CAPS = (48, 128)
SEED = 11920261212
DEFAULT_OUTPUT = ROOT / "research/reading/room-budget-20261212"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def design():
    tables = protocol.read(HERE / "cards.json")
    cases = []
    order = {}
    rng = random.Random(SEED)
    old = protocol.read(BASE / "cards.json")
    old_rows = {tuple(r) for group in old.values() if isinstance(group, list)
                for table in group for r in table["records"]}
    all_codes = set()
    for table in tables:
        rows = table["records"]
        require(len(rows) == 4 and len({tuple(r[:3]) for r in rows}) == 4, table["parent"])
        require(all(tuple(row) not in old_rows for row in rows), "old row")
        codes = [number for row in rows for number in row[3:]]
        require(len(codes) == 8 and len(set(codes)) == 8 and not all_codes.intersection(codes), codes)
        all_codes.update(codes)
        questions = table["questions"]
        require(sorted(row[1] for row in questions) == [1, 2], "source positions")
        require(sorted(row[2] for row in questions) == sorted(["教室号", "材料柜号"]), "target fields")
        short_first = rng.randrange(2)
        for j, (qid, cite, field) in enumerate(questions):
            campus, day, subject, room, locker = rows[cite-1]
            target = room if field == "教室号" else locker
            wording = engine.RULES["prompt"]
            lines = [f"[{n}] {r[0]}校区 | " + " | ".join(r[1:]) for n, r in enumerate(rows, 1)]
            question = f"{campus}校区{day}的{subject}课，{field}是多少？"
            user = "\n".join([wording["header"], *lines, question, wording["common"], wording["1"]])
            prompt = "<|im_start|>user\n"+user+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
            require(user.count(target) == 1 and target in lines[cite-1], qid)
            cases.append(dict(id=qid, parent=table["parent"], cite=cite, target=target, field=field,
                              user=user, prompt=prompt, prompt_sha256=protocol.digest(prompt.encode())))
            order[qid] = CAPS if j == short_first else tuple(reversed(CAPS))
    require(len({q["id"] for q in cases}) == len(cases) == 24, "24 unique questions")
    require(len({t["parent"] for t in tables}) == 12, "12 source tables")
    require(set(Counter((q["cite"],q["field"]) for q in cases).values()) == {6}, "balance")
    rng.shuffle(cases)
    schedule = [(q["id"], cap) for q in cases for cap in order[q["id"]]]
    return cases, schedule


def payload(case, cap):
    return dict(engine.RULES["generation"], prompt=case["ids"], n_predict=cap)


def sha_request(case, cap):
    return protocol.digest(protocol.encoded(payload(case, cap)))


def inputs():
    return {p.name: engine.sha(p) for p in (HERE/"plan.md", HERE/"cards.json", Path(__file__),
                                            BASE/"rules.json", BASE/"protocol.py", BASE/"collect.py")}


def validate_plan(plan):
    cases, order = design()
    require(plan["inputs"] == inputs() and plan["controls"] == protocol.controls(), "source identity")
    require(plan["seed"] == SEED and plan["caps"] == list(CAPS), "frozen settings")
    for authored, saved in zip(cases, plan["cases"], strict=True):
        require(all(saved[k] == v for k,v in authored.items()), authored["id"])
        require(1 < len(saved["ids"]) == saved["input_tokens"] <= engine.LIMIT["input_tokens"], "input length")
        require(len(saved["ids"]) + max(CAPS) <= engine.LIMIT["context"], "context")
    index = {r["id"]:r for r in plan["cases"]}
    for pos, ((qid, cap), saved) in enumerate(zip(order, plan["schedule"], strict=True), 1):
        require(saved == dict(position=pos, question=qid, cap=cap, request_sha256=sha_request(index[qid], cap)),
                f"request at position {pos}")


def freeze(args, log):
    cases, order = design()
    runtime = engine.identity(args)
    args.output.mkdir(parents=True, exist_ok=False)
    log.mkdir(parents=True, exist_ok=False)
    with engine.service(args, log) as send:
        result = [engine.render(send, q) for q in cases]
    for case in result:
        del case["request_sha256"]  # render supplies a single default request. Both are indexed below.
    index = {q["id"]:q for q in result}
    schedule = [dict(position=i, question=q, cap=n, request_sha256=sha_request(index[q], n))
                for i, (q,n) in enumerate(order, 1)]
    plan = dict(caps=list(CAPS), seed=SEED, inputs=inputs(), runtime=runtime, controls=protocol.controls(),
                frozen_utc=engine.now(), cases=result, schedule=schedule)
    validate_plan(plan)
    protocol.save(args.output/"freeze.json", plan)
    print("Frozen", len(result), "questions and", len(schedule), "requests", engine.sha(args.output/"freeze.json"))


def observed(record, case, job):
    require(all(record.get(k) == v for k,v in job.items()), "attempt identity")
    raw = record.get("body")
    if raw is not None:
        require(protocol.digest(raw.encode()) == record["response_sha256"], "response digest")
    zero = dict(stop="error", delivered=False, first=0, full=0, count=None, ids=None)
    if record["http"] != 200 or raw is None:
        return dict(zero, issue=record["error"])
    try:
        b = json.loads(raw)
        require(b["model"] == "room-06b" and b["id_slot"] == 0 and b["stop"] is True, "server slot")
        require(b["prompt"] == case["prompt"] and b["truncated"] is False, "prompt")
        timings = b["timings"]
        require(timings["cache_n"] == 0 and b["tokens_evaluated"] == timings["prompt_n"] == len(case["ids"]), "prompt count")
        for k in ("n_predict", "temperature", "seed", "stream"):
            require(b["generation_settings"][k] == payload(case, job["cap"])[k], k)
        count = b["tokens_predicted"]
        require(count == timings["predicted_n"] == len(b["tokens"]) and 0 < count <= job["cap"], "output count")
        stop = b["stop_type"]
        require(stop == "eos" or (stop == "limit" and count == job["cap"]), "stop type")
        delivered = engine.delivery(b, case)
        grade = protocol.score(b["content"], case["target"], case["cite"], "11", delivered)
        return dict(stop=stop, delivered=delivered, first=grade["success"], full=grade["full"],
                    count=count, ids=b["tokens"])
    except (ValueError, KeyError, TypeError) as exc:
        return dict(zero, issue=f"{type(exc).__name__}: {exc}")


def collect(args, log, plan):
    require(engine.sha(args.output/"freeze.json") == args.expected_freeze, "supply the frozen digest")
    require(engine.identity(args) == plan["runtime"], "engine or model changed")
    directory = args.output/"attempts"
    log.mkdir(parents=True, exist_ok=False)
    directory.mkdir(exist_ok=False)
    cases = {r["id"]:r for r in plan["cases"]}
    start, utc = monotonic(), engine.now()
    with engine.service(args, log) as send:
        ready = monotonic()-start
        for job in plan["schedule"]:
            case = cases[job["question"]]
            request = payload(case, job["cap"])
            record = dict(job, started_utc=engine.now(), http=None)
            tick = monotonic()
            try:
                raw = send("/completion", request)
                record.update(http=200, body=raw.decode(), response_sha256=protocol.digest(raw))
            except HTTPError as exc:
                raw = exc.read()
                record.update(http=exc.code, error="HTTPError", response_sha256=protocol.digest(raw),
                              body=raw.decode())
            except (OSError, UnicodeError) as exc:
                record["error"] = type(exc).__name__
            record.update(ended_utc=engine.now(), seconds=monotonic()-tick)
            state = observed(record, case, job)
            path = directory / f"{job['position']:02}-{case['id']}-{job['cap']}.json"
            protocol.save(path, record)
            print(path.stem, state["stop"], flush=True)
    protocol.save(args.output/"run.json", dict(freeze_sha256=args.expected_freeze, started_utc=utc,
                  ended_utc=engine.now(), wall_seconds=monotonic()-start, ready_seconds=ready,
                  server_log_sha256=engine.sha(log/"server.log")))
    replay(args.output, plan)


def replay(root, plan):
    run = protocol.read(root/"run.json")
    require(engine.sha(root/"freeze.json") == run["freeze_sha256"], "freeze drift")
    cases = {r["id"]:r for r in plan["cases"]}
    pairs = {q:{} for q in cases}
    hashes = {}
    for job in plan["schedule"]:
        case = cases[job["question"]]
        path = root/"attempts"/f"{job['position']:02}-{case['id']}-{job['cap']}.json"
        hashes[path.name] = engine.sha(path)
        pairs[case["id"]][job["cap"]] = observed(protocol.read(path), case, job)
    require(set(hashes) == {p.name for p in (root/"attempts").iterdir()}, "unexpected attempts")
    rows = []
    for qid, pair in pairs.items():
        a,b = (pair[n] for n in CAPS)
        comparable = a["ids"] is not None and b["ids"] is not None
        prefix = a["ids"] == b["ids"][:len(a["ids"])] if comparable else None
        same = a["ids"] == b["ids"] if comparable else None
        for item in (a,b):
            del item["ids"]
        rows.append(dict(question=qid, parent=cases[qid]["parent"], first_cap=next(iter(pair)),
                         short=a, long=b, short_is_prefix=prefix, identical_tokens=same))
    transitions = Counter(f"{r['short']['stop']} -> {r['long']['stop']}" for r in rows)
    totals = {}
    for key in ("short","long"):
        totals[key] = {k:sum(r[key][k] for r in rows) for k in ("delivered","first","full")}
        totals[key]["predicted_tokens"] = sum(r[key]["count"] or 0 for r in rows)
    limited = [r for r in rows if r["short"]["stop"] == "limit"]
    changed = [r["long"]["full"] - r["short"]["full"] for r in rows]
    summary = dict(questions=len(rows), totals=totals, stops=dict(transitions), short_limits=len(limited),
                   limits_to_delivered=sum(r["long"]["delivered"] for r in limited),
                   limits_to_joint_success=sum(r["long"]["full"] for r in limited),
                   gained=changed.count(1), lost=changed.count(-1), net=sum(changed),
                   prefix_mismatches=[r["question"] for r in rows if r["short_is_prefix"] is False])
    result = dict(freeze=run["freeze_sha256"], run=engine.sha(root/"run.json"),
                  attempts=hashes, summary=summary, questions=rows)
    path = root/"scores.json"
    if path.exists():
        require(protocol.read(path) == result, "scores differ")
    else:
        protocol.save(path, result)
    print(json.dumps(summary, ensure_ascii=False))


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions for the pinned runtime checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["freeze","run","replay"])
    for option in ("model","engine","log-root"):
        parser.add_argument("--"+option, type=Path)
    parser.add_argument("--output",type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument("--port",type=int,default=18519)
    parser.add_argument("--expected-freeze")
    args = parser.parse_args()
    args.output = args.output.resolve()
    if args.phase != "freeze":
        plan = protocol.read(args.output/"freeze.json")
        validate_plan(plan)
        if args.phase == "replay":
            replay(args.output, plan)
            return
    if not all((args.model, args.engine, args.log_root)):
        parser.error("generation and freezing need --model, --engine and --log-root")
    args.model = args.model.resolve(strict=True)
    args.engine = args.engine.resolve(strict=True)
    log = args.log_root.resolve() / args.phase
    if args.phase == "freeze":
        freeze(args, log)
    else:
        collect(args, log, plan)


if __name__ == "__main__":
    main()
