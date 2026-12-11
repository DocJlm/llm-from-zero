"""Read the original responses for one question or compare all 24 pairs offline."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = ROOT / "research/reading/room-budget-20261212"
FREEZE = "24f268087bbe982f1b3a42089dff59b05166657911a94695397844889eb43f59"
SCORES = "a7f3b622b97b029e0df139d3175663e1fb0bd794301b19502c205b7b9da549fb"


def expect(condition, name):
    if not condition:
        raise ValueError(f"Evidence differs: {name}")


def read(path, digest):
    raw = path.read_bytes()
    expect(sha256(raw).hexdigest() == digest, path.name)
    return json.loads(raw)


def inspect():
    plan = read(EVIDENCE/"freeze.json", FREEZE)
    scores = read(EVIDENCE/"scores.json", SCORES)
    clock = read(EVIDENCE/"run.json", scores["run"])
    expect(scores["freeze"] == clock["freeze_sha256"] == FREEZE, "run identity")
    tables = read(HERE/"cards.json", plan["inputs"]["cards.json"])
    cases = {r["id"]:r for r in plan["cases"]}
    recorded = {r["question"]:r for r in scores["questions"]}
    jobs = {(j["question"],j["cap"]):j for j in plan["schedule"]}
    expect(len(tables)==12 and len(cases)==24 and len(jobs)==48, "design")
    rows, durations = [], []
    for table in tables:
        passages = [f"[{index}] {campus}校区 | {day} | {course} | {room} | {locker}"
                    for index,(campus, day, course, room, locker) in enumerate(table["records"], 1)]
        for qid, cite, field in table["questions"]:
            case = cases[qid]
            campus, day, course, room, locker = table["records"][cite-1]
            target = {"教室号":room, "材料柜号":locker}[field]
            question = f"{campus}校区{day}的{course}课，{field}是多少？"
            expect(case["target"] == target and case["cite"] == cite and case["parent"] == table["parent"], qid)
            expect(case["user"].splitlines()[1:5] == passages and case["user"].splitlines()[5] == question, qid)
            outputs, token_ids = [], []
            for cap, key in ((48,"short"), (128,"long")):
                job = jobs[(qid, cap)]
                member = f"{job['position']:02}-{qid}-{cap}.json"
                attempt = read(EVIDENCE/"attempts"/member, scores["attempts"][member])
                expect(all(attempt[k] == v for k,v in job.items()), member)
                params = dict(n_predict=cap, temperature=0, seed=42, stream=False,
                              cache_prompt=False, return_tokens=True, prompt=case["ids"])
                raw_request = (json.dumps(params, ensure_ascii=False, indent=2)+"\n").encode()
                # Field order is part of this collector's wire encoding.
                expect(sha256(raw_request).hexdigest()==job["request_sha256"], member)
                raw = attempt["body"].encode()
                expect(attempt["http"] == 200 and sha256(raw).hexdigest()==attempt["response_sha256"], member)
                body = json.loads(raw)
                t, settings = body["timings"], body["generation_settings"]
                expect(settings["n_predict"]==cap and settings["temperature"]==0 and
                       settings["seed"]==42 and settings["stream"] is False, member)
                expect(body["prompt"]==case["prompt"] and t["cache_n"]==0 and
                       body["tokens_evaluated"]==t["prompt_n"]==len(case["ids"]), member)
                count, stop = body["tokens_predicted"], body["stop_type"]
                expect(count==len(body["tokens"])==t["predicted_n"] and 0<count<=cap, member)
                expect(stop=="eos" or (stop=="limit" and count==cap), member)
                text = body["content"]
                ends = stop=="eos" and body["stop"] and not body["truncated"] and bool(text.strip())
                lines = [s.strip() for s in text.strip().splitlines()]
                first = bool(ends and lines and lines[0]==target)
                correct = ends and lines==[target, str(cite)]
                evidence = recorded[qid][key]
                expect([stop, ends, int(first), int(correct), count] ==
                       [evidence[k] for k in ("stop","delivered","first","full","count")], member)
                outputs.append(dict(cap=cap, stop=stop, count=count, text=text, delivered=ends,
                                    first=int(first), full=int(correct)))
                token_ids.append(body["tokens"])
                durations.append(attempt["seconds"])
            prefix = token_ids[0] == token_ids[1][:len(token_ids[0])]
            same = token_ids[0] == token_ids[1]
            expect(prefix == recorded[qid]["short_is_prefix"] and same == recorded[qid]["identical_tokens"], qid)
            rows.append(dict(id=qid, table=table["parent"], question=question, rows=passages, target=target,
                             cite=cite, outputs=outputs, prefix=prefix, identical=same,
                             first_cap=recorded[qid]["first_cap"]))
    expect(set(scores["attempts"])=={p.name for p in (EVIDENCE/"attempts").iterdir()}, "attempt names")
    totals = [{k:sum(r["outputs"][i][k] for r in rows) for k in ("delivered","first","full","count")}
              for i in range(2)]
    ends = Counter(tuple(o["stop"] for o in r["outputs"]) for r in rows)
    by_table = {}
    for table in tables:
        subset = [r for r in rows if r["table"]==table["parent"]]
        expect(len(subset)==2 and sorted(r["first_cap"] for r in subset)==[48,128], table["parent"])
        by_table[table["parent"]] = [sum(r["outputs"][i]["full"] for r in subset) for i in range(2)]
    short_limit = [r for r in rows if r["outputs"][0]["stop"]=="limit"]
    difference = [r["outputs"][1]["full"]-r["outputs"][0]["full"] for r in rows]
    summary = dict(questions=len(rows), short=totals[0], long=totals[1], short_limits=len(short_limit),
                   limits_to_delivered=sum(r["outputs"][1]["delivered"] for r in short_limit),
                   limits_to_full=sum(r["outputs"][1]["full"] for r in short_limit),
                   gained=difference.count(1), lost=difference.count(-1), net=sum(difference),
                   prefix=sum(r["prefix"] for r in rows), identical=sum(r["identical"] for r in rows),
                   stops={" -> ".join(k):v for k,v in sorted(ends.items())}, full_by_table=by_table,
                   input_tokens=sum(len(r["ids"]) for r in cases.values())*2,
                   request_seconds=sum(durations), wall_seconds=clock["wall_seconds"], ready_seconds=clock["ready_seconds"])
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", choices=[f"N{i:02}" for i in range(1,25)])
    args = parser.parse_args()
    rows, summary = inspect()
    if args.question:
        row = next(r for r in rows if r["id"] == args.question)
        print(*row["rows"], row["question"], sep="\n")
        print(f"目标 {row['target']}，依据第 {row['cite']} 段")
        for o in row["outputs"]:
            print(f"\n上限 {o['cap']}，实际 {o['count']}，停止 {o['stop']}，首行 {o['first']}，整份 {o['full']}")
            print(o["text"])
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
