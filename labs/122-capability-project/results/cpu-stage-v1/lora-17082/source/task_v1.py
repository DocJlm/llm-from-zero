"""Original ledger task and strict scoring. This module never runs a model."""
import json
import math

SYSTEM = (
    "Use only the records. SUM adds the two requested values; LOOKUP returns one value; COPY returns the given integer. "
    "A missing or conflicting requested value means insufficient. Equal duplicates count once. Ignore unrequested keys. "
    'Return only {"status":"ok","value":integer} or {"status":"insufficient","value":null}.'
)
BOS, EOS, PAD = 256, 257, 258
OUTCOMES = ("not_ended", "encoding_error", "format_error", "unnecessary_refusal",
            "unsupported_answer", "wrong_value", "correct")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(items):
    output = {}
    for key, value in items:
        require(key not in output, "duplicate JSON key")
        output[key] = value
    return output


def bad_constant(_):
    raise ValueError("non-finite JSON number")


def finite_float(value):
    number = float(value)
    require(math.isfinite(number), "non-finite JSON number")
    return number


def load_json(value):
    return json.loads(value, object_pairs_hook=pairs,
                      parse_constant=bad_constant, parse_float=finite_float)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def validate_input(data):
    require(type(data) is dict and set(data) == {"operation", "records", "query", "copy_value"}, "input keys")
    operation = data["operation"]
    require(operation in ("SUM", "LOOKUP", "COPY"), "operation")
    records, query = data["records"], data["query"]
    require(type(records) is list and type(query) is list, "input lists")
    for pair in records:
        require(type(pair) is list and len(pair) == 2, "record pair")
        key, value = pair
        require(type(key) is str and key.isascii() and key.isalpha() and key.islower(), "record key")
        require(type(value) is int and 0 <= value <= 999, "record integer")
    require(all(type(key) is str and key.isascii() and key.isalpha() and key.islower() for key in query), "query key")
    require(len(query) == len(set(query)), "repeated query key")
    if operation == "COPY":
        require(not records and not query, "copy has no records or query")
        require(type(data["copy_value"]) is int and 0 <= data["copy_value"] <= 999, "copy integer")
    else:
        require(data["copy_value"] is None, "non-copy value")
        require(len(query) == (2 if operation == "SUM" else 1), "query arity")


def reference(data):
    validate_input(data)
    if data["operation"] == "COPY":
        return {"status": "ok", "value": data["copy_value"]}
    values = []
    for key in data["query"]:
        evidence = {value for name, value in data["records"] if name == key}
        if len(evidence) != 1:
            return {"status": "insufficient", "value": None}
        values.append(next(iter(evidence)))
    return {"status": "ok", "value": sum(values)}


def user_text(data, template):
    validate_input(data)
    require(template in ("a", "b"), "template")
    op = data["operation"]
    if op == "COPY":
        return (f"Task: COPY\nNumber: {data['copy_value']}" if template == "a"
                else f"Return this integer unchanged (COPY): {data['copy_value']}")
    if template == "a":
        records = ", ".join(f"{key}={value}" for key, value in data["records"])
        return f"Records: {records}\nTask: {op} " + "+".join(data["query"])
    records = "\n".join(f"- {key}: {value}" for key, value in reversed(data["records"]))
    query = " and ".join(data["query"])
    instruction = f"add the counts for {query} (SUM)" if op == "SUM" else f"find the count for {query} (LOOKUP)"
    return f"Task: {instruction}.\nRecords:\n{records}"


def cpu_example(row, context=512):
    require(type(context) is int and context > 0, "context")
    prefix = (SYSTEM + "\n\n" + row["user"] + "\nAnswer:").encode("utf-8")
    answer = row["answer"].encode("utf-8")
    require(answer, "empty answer")
    tokens = [BOS, *prefix, *answer, EOS]
    require(len(tokens) - 1 <= context, "example exceeds context; no truncation")
    # Labels align with full tokens before the single causal shift.
    labels = [-100] * (1 + len(prefix)) + [*answer, EOS]
    return {"input_ids": tokens[:-1], "labels": labels[1:],
            "answer_bytes": len(answer), "eos_targets": 1,
            "supervised_targets": len(answer) + 1, "prefix_bytes": len(prefix)}


def score_bytes(raw, normal_end, data):
    require(type(raw) is bytes and type(normal_end) is bool, "raw bytes and explicit end flag required")
    expected = reference(data)
    if not normal_end:
        return {"outcome": "not_ended", "correct": False}
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeError:
        return {"outcome": "encoding_error", "correct": False}
    try:
        require(len(raw) <= 8192, "answer too large")
        answer = load_json(text)
        require(type(answer) is dict and set(answer) == {"status", "value"}, "answer keys")
        require(answer["status"] in ("ok", "insufficient"), "answer status")
        if answer["status"] == "ok":
            require(type(answer["value"]) is int, "answer integer")
        else:
            require(answer["value"] is None, "insufficient null")
    except (ValueError, TypeError, RecursionError):
        return {"outcome": "format_error", "correct": False}
    if answer["status"] != expected["status"]:
        outcome = "unnecessary_refusal" if answer["status"] == "insufficient" else "unsupported_answer"
    elif answer["value"] != expected["value"]:
        outcome = "wrong_value"
    else:
        outcome = "correct"
    return {"outcome": outcome, "correct": outcome == "correct"}


def outcome_counts(results):
    require(type(results) is list and bool(results), "nonempty score list")
    counts = {name: 0 for name in OUTCOMES}
    for result in results:
        require(type(result) is dict and result.get("outcome") in OUTCOMES, "score outcome")
        require(type(result.get("correct")) is bool
                and result["correct"] == (result["outcome"] == "correct"), "score consistency")
        counts[result["outcome"]] += 1
    return {"attempts": len(results), "counts": counts,
            "accuracy": counts["correct"] / len(results)}


def paired_retention(before, after):
    require(type(before) is dict and type(after) is dict and bool(before), "paired score dictionaries")
    require(set(before) == set(after), "paired IDs differ")
    require(all(type(v) is bool for v in [*before.values(), *after.values()]), "paired booleans")
    cells = {"kept": 0, "lost": 0, "gained": 0, "neither": 0}
    for key, old in before.items():
        new = after[key]
        cells["kept" if old and new else "lost" if old else "gained" if new else "neither"] += 1
    base_correct = cells["kept"] + cells["lost"]
    return {**cells, "n": len(before), "base_correct": base_correct,
            "accuracy_delta": (cells["gained"] - cells["lost"]) / len(before),
            "retained_among_base_correct": cells["kept"] / base_correct if base_correct else None,
            "retention_not_applicable_reason": None if base_correct else "base_correct_is_zero"}
