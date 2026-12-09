"""Independently reclassify CPU generated IDs and compare every replay step to V2."""
from collections import Counter, defaultdict
from importlib import import_module
import json
import math
from pathlib import Path
import sys

from part17_reader_zip import digest, read, write

RUN = import_module("part17-lab122-run")


def lines(path):
    return [json.loads(row) for row in path.read_bytes().splitlines()]


def exact_object(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate keys")
    return dict(pairs)


def expected(row):
    x = row["input"]
    values = defaultdict(set)
    for key, n in x["records"]:
        values[key].add(n)
    if x["operation"] == "COPY":
        result = x["copy_value"]
    else:
        assert x["operation"] in {"LOOKUP", "SUM"}
        if any(len(values[k]) != 1 for k in x["query"]):
            return {"status":"insufficient", "value":None}
        result = sum(min(values[k]) for k in x["query"])
    return {"status":"ok", "value":result}


def classify(r, row):
    ids = r["sampled_ids"]
    assert all(type(i) is int and 0 <= i < 259 for i in ids)
    assert 0 < len(ids) <= 64 and 257 not in ids[:-1]
    end = ids[-1] == 257
    assert r["normal_end"] == end
    reason = "eos" if end else "step_budget" if len(ids) == 64 else "context_limit"
    assert r["stop_reason"] == reason
    if reason == "context_limit":
        assert len(r["prompt_ids"])+len(ids) > 512
    answer = ids[:-1] if end else ids
    illegal = [i for i,n in enumerate(answer) if n>=256]
    assert r["illegal_protocol_ids"] == illegal and r["answer_token_ids"] == answer
    raw = None if illegal else bytes(answer)
    assert r["raw_hex"] == (None if raw is None else raw.hex())
    truth = expected(row)
    assert truth == json.loads(row["answer"])
    if not end:
        return "not_ended"
    if illegal:
        return "format_error"
    try:
        obj = json.loads(raw.decode("utf8"), object_pairs_hook=exact_object)
    except UnicodeDecodeError:
        return "encoding_error"
    except ValueError:
        return "format_error"
    if type(obj) is not dict or set(obj) != {"status", "value"}:
        return "format_error"
    if obj["status"] == "ok" and type(obj["value"]) is int:
        if truth["value"] is None:
            return "unsupported_answer"
        return "correct" if obj == truth else "wrong_value"
    if obj == {"status":"insufficient","value":None}:
        return "correct" if obj == truth else "unnecessary_refusal"
    return "format_error"


def compare(x, y):
    assert x.keys() == y.keys()
    assert all(x[k] == y[k] for k in x if k != 'trace')
    assert len(x["trace"]) == len(x["sampled_ids"]) == x["generated_steps"]
    diff = []
    for i, (a,b) in enumerate(zip(x["trace"],y["trace"],strict=True)):
        for item in (a, b):
            assert item["step"] == i+1 and item["input_length"] == len(x["prompt_ids"])+i
            assert item["sampled_id"] == x["sampled_ids"][i]
        key = "unrestricted_log_probability"
        assert a.keys() == b.keys() and all(a[k] == b[k] for k in a if k != key)
        assert math.isfinite(a[key]) and math.isfinite(b[key])
        diff.append(abs(a[key]-b[key]))
    return max(diff)


def inspect(dst):
    stage = read(dst/"receipt.json")
    assert stage["launcher"] == digest(Path(RUN.__file__)) and stage["archive"] == digest(RUN.ZIP)
    assert [s["exit"] for s in stage["executions"]] == [0,0]
    for tag,s in zip(["reader","full"],stage["executions"]):
        assert digest(dst/(tag+".log")) == s["log"]
    for item in read(dst/"MANIFEST.json")["files"]:
        assert digest(dst/item["path"]) == item["sha256"]
    lab = dst/RUN.LAB
    prepared = lab/"results/data-stage-v1/prepared"
    old, new = lab/RUN.SCORED, dst/"full"
    selection = "selection-before-scoring.json"
    a, b = [read(f/selection) for f in (old,new)]
    for item in (a,b):
        for c in item["checkpoints"]:
            c.pop("checkpoint")
            assert stage["checkpoints"][c["name"]] == c["sha256"]
    assert a == b and digest(prepared/"manifest.json") == a["prepared_manifest_sha256"]
    reports = [read(d/"report.json") for d in (old,new)]
    timing = "seconds_including_nll_and_files"
    times = [r.pop(timing) for r in reports]
    assert reports[0] == reports[1], "report changed beyond timing"
    report = reports[1]
    assert report["passed"] and not report["public_model_execution"] and not report["optimizer_updates"]
    counts, paired, records = [], [], {}
    for r in a["roles"]:
        questions = lines(prepared/(r+".jsonl"))
        for name in stage["checkpoints"]:
            files = [d/name/(r+".jsonl") for d in (old,new)]
            table, errors, outcomes, steps = {}, [], Counter(), 0
            for q,x,y in zip(questions,lines(files[0]),lines(files[1]),strict=True):
                assert x["id"] == q["id"] and x["id"] not in table
                for key in ["parent_id","split","case","task"]:
                    assert x[key] == q[key]
                errors.append(compare(x,y))
                outcome = classify(y,q)
                assert y["score"]["outcome"] == outcome and y["score"]["correct"] == (outcome == "correct")
                table[x["id"]] = (q["task"], outcome == "correct")
                outcomes[outcome] += 1
                steps += len(y["sampled_ids"])
            scored = report["results"][name][r]
            assert outcomes == Counter(scored["generation"]["counts"]) and max(errors)<=1e-6
            teacher = scored["teacher_forced"]
            assert [e["id"] for e in teacher["examples"]] == list(table)
            for kind in ("content", "eos"):
                total = math.fsum(e[kind+"_nll_sum"] for e in teacher["examples"])
                n = sum(e[kind+"_targets"] for e in teacher["examples"])
                assert n == teacher[kind+"_targets"]
                assert math.isclose(total/n, teacher[kind+"_mean_nll"], rel_tol=1e-12)
            records[name,r] = table
            counts.append(dict(name=name,role=r,rows=len(table),steps=steps,outcomes=dict(outcomes),
                               max_logp_error=max(errors),reference=digest(files[0]),replay=digest(files[1]),
                               content_mean_nll=teacher["content_mean_nll"]))
    for name, by_role in report["old_task_retention"].items():
        for r, by_task in by_role.items():
            for task, saved in by_task.items():
                correct = lambda model:{k for k,(t,ok) in records[model,r].items() if t==task and ok}
                base, now = correct("base"), correct(name)
                ids = {k for k,(t,_) in records["base",r].items() if t==task}
                cells = dict(kept=base & now, lost=base-now, gained=now-base, neither=ids-base-now)
                assert all(saved[k] == len(s) for k,s in cells.items())
                rate = len(cells["kept"])/len(base) if base else None
                assert saved["retained_among_base_correct"] == rate
                assert saved["retention_not_applicable_reason"] == (None if base else "base_correct_is_zero")
                assert saved["accuracy_delta"] == (len(now)-len(base))/len(ids)
                paired.append(dict(name=name,role=r,task=task,retention=rate,
                                   ids={k:sorted(s) for k,s in cells.items()}))
    assert len(counts) == 35 and len(paired) == 36
    assert sum(c["rows"] for c in counts) == report["attempts"] == 1120
    assert sum(c["steps"] for c in counts) == report["greedy_generated_steps"] == 50565
    small = read(dst/"reader/report.json")
    assert small["passed"] and small["generated_attempts"] == 16
    return dict(stage=stage,reader=small,review=digest(Path(__file__)),report_equal_excluding_time=True,
                reference_seconds=times[0],replay_seconds=times[1],
                summary={k:v for k,v in report.items() if k not in ("results","old_task_retention")},
                original_report=digest(old/"report.json"),fresh_report=digest(new/"report.json"),
                max_logp_error=max(c["max_logp_error"] for c in counts),
                identical_jsonl=sum(c["reference"]==c["replay"] for c in counts),
                files=counts,paired=paired)


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("assertions required")
    data = inspect(Path(sys.argv[1]).resolve())
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_suffix(".json")
    if output.exists():
        assert read(output) == data
    else:
        write(output,data)
    print(data["summary"],data["max_logp_error"],data["identical_jsonl"],len(data["paired"]))
