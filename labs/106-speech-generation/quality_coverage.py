"""Exact aggregation of the Lab106 C author tables; no audio or model inference."""
from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction


STATUSES = ("complete", "truncated", "error", "not_started", "cancelled_expected")
AUDIO_STATUSES = {"complete", "truncated", "cancelled_expected"}
PAYLOAD_KEYS = {
    "materials", "systems", "policy", "runs", "rating_plan", "ratings",
    "preferences", "word_error_counts", "latency_cases", "annotation_case",
}


def obj(value, keys, where):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError(f"{where}: exact object fields required")


def sequence(value, where):
    if type(value) is not list:
        raise ValueError(f"{where}: list required")
    return value


def text(value, where):
    if type(value) is not str or not value.strip():
        raise ValueError(f"{where}: nonempty string required")
    return value


def integer(value, lower, where, upper=None):
    if type(value) is not int or value < lower or (upper is not None and value > upper):
        raise ValueError(f"{where}: integer outside declared range")
    return value


def choice(value, allowed, where):
    text(value, where)
    if value not in allowed:
        raise ValueError(f"{where}: unknown value")


def unique(key, seen, where):
    if key in seen:
        raise ValueError(f"{where}: duplicate key")
    seen.add(key)


def strings(value, where, distinct=False):
    seen = set()
    for v in sequence(value, where):
        text(v, where)
        if distinct:
            unique(v, seen, where)


def run_key(row):
    return row["material_id"], row["system"], row["attempt"]


def validate(payload):
    """Validate identities and joins before calculating any aggregate."""
    obj(payload, PAYLOAD_KEYS, "payload")
    systems = payload["systems"]
    strings(systems, "systems", distinct=True)
    if not systems:
        raise ValueError("systems: at least one system required")
    policy = payload["policy"]
    obj(policy, {"primary_attempt", "max_attempts"}, "policy")
    integer(policy["primary_attempt"], 1, "primary_attempt", 1)
    integer(policy["max_attempts"], 2, "max_attempts", 2)
    materials = {}
    for row in sequence(payload["materials"], "materials"):
        obj(row, {"id", "language", "task", "stratum", "text",
                  "acceptable_readings", "conditions"}, "material")
        text(row["id"], "material id")
        if row["id"] in materials:
            raise ValueError("material: duplicate id")
        choice(row["language"], {"zh", "en", "mixed"}, "language")
        choice(row["task"], {"tts", "interrupt"}, "task")
        text(row["stratum"], "stratum")
        text(row["text"], "material text")
        strings(row["acceptable_readings"], "acceptable_readings")
        strings(row["conditions"], "conditions")
        materials[row["id"]] = row

    def linked(row, where):
        text(row["material_id"], where + " material")
        text(row["system"], where + " system")
        integer(row["attempt"], 1, where + " attempt", policy["max_attempts"])
        if row["material_id"] not in materials or row["system"] not in systems:
            raise ValueError(where + ": unregistered material or system")

    runs = {}
    for row in sequence(payload["runs"], "runs"):
        obj(row, {"material_id", "system", "attempt", "status", "produced_audio"}, "run")
        linked(row, "run")
        choice(row["status"], STATUSES, "run status")
        if type(row["produced_audio"]) is not bool:
            raise ValueError("run: produced_audio must be bool")
        if row["produced_audio"] != (row["status"] in AUDIO_STATUSES):
            raise ValueError("run: status/audio mismatch in this authored contract")
        if row["status"] == "cancelled_expected" and materials[row["material_id"]]["task"] != "interrupt":
            raise ValueError("run: expected cancellation requires interrupt task")
        key = run_key(row)
        if key in runs:
            raise ValueError("run: duplicate key")
        runs[key] = row

    slots, semantic = {}, set()
    for row in sequence(payload["rating_plan"], "rating_plan"):
        obj(row, {"slot_id", "material_id", "system", "attempt",
                  "listener_id", "question_id"}, "rating plan")
        linked(row, "rating plan")
        text(row["slot_id"], "slot id")
        text(row["listener_id"], "listener id")
        choice(row["question_id"], {"naturalness-v1"}, "question")
        if row["slot_id"] in slots or run_key(row) not in runs:
            raise ValueError("rating plan: duplicate id or missing run")
        unique((*run_key(row), row["listener_id"], row["question_id"]), semantic, "rating plan")
        slots[row["slot_id"]] = row
    score_slots = set()
    for row in sequence(payload["ratings"], "ratings"):
        obj(row, {"slot_id", "score"}, "rating")
        text(row["slot_id"], "rating slot")
        integer(row["score"], 1, "score", 5)
        unique(row["slot_id"], score_slots, "rating")
        if row["slot_id"] not in slots:
            raise ValueError("rating: unknown slot")
        if runs[run_key(slots[row["slot_id"]])]["status"] != "complete":
            raise ValueError("rating: stimulus is not a complete output")

    pref_ids, pref_keys = set(), set()
    for row in sequence(payload["preferences"], "preferences"):
        obj(row, {"id", "material_id", "listener_id", "order", "choice"}, "preference")
        for key in ("id", "material_id", "listener_id"):
            text(row[key], "preference " + key)
        unique(row["id"], pref_ids, "preference id")
        unique((row["material_id"], row["listener_id"]), pref_keys, "preference")
        strings(row["order"], "preference order", distinct=True)
        if set(row["order"]) != {"A", "B"}:
            raise ValueError("preference: order must contain A and B once")
        choice(row["choice"], {"A", "B", "tie", "unavailable"}, "preference choice")
        if any(runs.get((row["material_id"], s, 1), {}).get("status") != "complete" for s in ("A", "B")):
            raise ValueError("preference: complete A/B primary outputs required")

    seen = set()
    for row in sequence(payload["word_error_counts"], "word_error_counts"):
        obj(row, {"id", "reference_tokens", "hypothesis_tokens", "S", "D", "I"}, "edit counts")
        text(row["id"], "edit id")
        unique(row["id"], seen, "edit")
        strings(row["reference_tokens"], "reference tokens")
        strings(row["hypothesis_tokens"], "hypothesis tokens")
        for key in ("S", "D", "I"):
            integer(row[key], 0, "edit " + key)
        n = len(row["reference_tokens"])
        if row["S"] + row["D"] > n or n - row["D"] + row["I"] != len(row["hypothesis_tokens"]):
            raise ValueError("edit counts: inconsistent lengths/counts")

    seen = set()
    for row in sequence(payload["latency_cases"], "latency_cases"):
        obj(row, {"id", "status", "ttfa_ms"}, "latency")
        text(row["id"], "latency id")
        unique(row["id"], seen, "latency")
        choice(row["status"], STATUSES, "latency status")
        if row["ttfa_ms"] is not None:
            integer(row["ttfa_ms"], 0, "ttfa_ms")
        if (row["ttfa_ms"] is not None) != (row["status"] in AUDIO_STATUSES):
            raise ValueError("latency: status/first-audio mismatch in this authored contract")

    annotation = payload["annotation_case"]
    obj(annotation, {"duration_ms", "reviewed_word_ids", "annotations"}, "annotation case")
    integer(annotation["duration_ms"], 1, "duration_ms")
    strings(annotation["reviewed_word_ids"], "reviewed words", distinct=True)
    seen = set()
    for row in sequence(annotation["annotations"], "annotations"):
        obj(row, {"id", "word_id", "category", "severity", "start_ms", "end_ms"}, "annotation")
        text(row["id"], "annotation id")
        text(row["word_id"], "word id")
        unique(row["id"], seen, "annotation")
        if row["word_id"] not in annotation["reviewed_word_ids"]:
            raise ValueError("annotation: word was not reviewed")
        choice(row["category"], {"pronunciation", "duration", "content"}, "category")
        integer(row["severity"], 1, "severity", 3)
        integer(row["start_ms"], 0, "start_ms")
        integer(row["end_ms"], 1, "end_ms", annotation["duration_ms"])
        if row["start_ms"] >= row["end_ms"]:
            raise ValueError("annotation: nonpositive interval")
    return materials, runs, slots


def ratio(numerator, denominator):
    return str(Fraction(numerator, denominator)) if denominator else None


def mean(values):
    return str(sum(values, Fraction(0)) / len(values)) if values else None


def coverage(rows):
    counts = Counter(r["status"] for r in rows)
    return {
        "planned": len(rows), "complete": counts["complete"],
        "ratio": ratio(counts["complete"], len(rows)),
        "statuses": {s: counts[s] for s in (*STATUSES, "missing")},
    }


def nearest_rank(values, numerator, denominator):
    if not values:
        return None
    rank = (numerator * len(values) + denominator - 1) // denominator
    return sorted(values)[rank - 1]


def analyze(payload):
    materials, runs, slots = validate(payload)
    systems = payload["systems"]
    primary = []
    for system in systems:
        for material_id, material in materials.items():
            row = runs.get((material_id, system, 1))
            primary.append({
                "material_id": material_id, "system": system, "attempt": 1,
                "task": material["task"], "stratum": material["stratum"],
                "record_present": row is not None,
                "status": row["status"] if row else "missing",
                "produced_audio": row["produced_audio"] if row else None,
            })
    registry = {
        "materials": len(materials), "systems": len(systems), "primary_planned": len(primary),
        "primary_recorded": sum(r["record_present"] for r in primary),
        "primary_started": sum(r["status"] not in {"missing", "not_started"} for r in primary),
        "all_run_records": len(runs),
        "retry_records": sum(r["attempt"] > 1 for r in runs.values()),
        "primary_statuses": coverage(primary)["statuses"],
    }
    tts = [r for r in primary if r["task"] == "tts"]
    first_tts = coverage(tts)
    first_tts["per_system"] = {s: coverage([r for r in tts if r["system"] == s]) for s in systems}
    first_tts["strata"] = {
        st: coverage([r for r in tts if r["stratum"] == st])
        for st in sorted({r["stratum"] for r in tts})
    }

    selected = []
    for slot in tts:
        attempts = sorted(
            (r for k, r in runs.items() if k[:2] == (slot["material_id"], slot["system"])),
            key=lambda r: r["attempt"],
        )
        complete = [r for r in attempts if r["status"] == "complete"]
        selected.append({
            "material_id": slot["material_id"], "system": slot["system"],
            "chosen_attempt": complete[0]["attempt"] if complete else None,
            "attempts": deepcopy(attempts),
        })
    chosen_count = sum(x["chosen_attempt"] is not None for x in selected)
    retry = {
        "planned_tts": len(tts), "complete": chosen_count, "ratio": ratio(chosen_count, len(tts)),
        "per_system_complete": {
            s: sum(x["system"] == s and x["chosen_attempt"] is not None for x in selected) for s in systems
        },
        "second_attempt_selected": [
            f'{x["material_id"]}-{x["system"]}-{x["chosen_attempt"]}'
            for x in selected if x["chosen_attempt"] is not None and x["chosen_attempt"] > 1
        ],
        "original_first_errors_retained": [
            f'{r["material_id"]}-{r["system"]}-1' for r in primary if r["status"] == "error"
        ],
        "no_complete": [f'{x["material_id"]}-{x["system"]}' for x in selected if x["chosen_attempt"] is None],
    }

    scores = {x["slot_id"]: x["score"] for x in payload["ratings"]}
    rating_rows, plan_rows = [], []
    for slot_id, slot in slots.items():
        eligible = runs[run_key(slot)]["status"] == "complete"
        plan_rows.append({
            **slot, "eligible": eligible,
            "status": "observed" if slot_id in scores else ("missing" if eligible else "unavailable"),
            "score": scores.get(slot_id),
        })
        if slot_id in scores:
            rating_rows.append({**slot, "score": scores[slot_id]})

    ratings, bounds = {}, {}
    for system in systems:
        rows = [r for r in rating_rows if r["system"] == system]
        per_item = defaultdict(list)
        for r in rows:
            per_item[r["material_id"]].append(r["score"])
        hist = Counter(r["score"] for r in rows)
        rated_runs = {run_key(r) for r in rows}
        all_complete = [k for k, r in runs.items() if r["system"] == system and r["status"] == "complete"]
        ratings[system] = {
            "rows": len(rows), "items": len(per_item), "total_score": sum(r["score"] for r in rows),
            "row_mean": mean([r["score"] for r in rows]),
            "item_mean": mean([Fraction(sum(v), len(v)) for v in per_item.values()]),
            "histogram": {str(n): hist[n] for n in range(1, 6)},
            "per_item": {k: {"count": len(v), "sum": sum(v), "mean": mean(v)} for k, v in sorted(per_item.items())},
            "coverage": {
                "all_materials": len(materials), "rated_materials": len(per_item),
                "all_complete_outputs": len(all_complete), "rated_outputs": len(rated_runs),
                "rated_output_fraction": ratio(len(rated_runs), len(all_complete)),
                "primary_complete_outputs": sum(k[2] == 1 for k in all_complete),
                "rated_primary_outputs": sum(k[2] == 1 for k in rated_runs),
            },
        }
        allocated = [r for r in plan_rows if r["system"] == system]
        eligible = [r for r in allocated if r["eligible"]]
        missing = sum(r["status"] == "missing" for r in eligible)
        total_score = sum(r["score"] for r in eligible if r["status"] == "observed")
        bounds[system] = {
            "planned": len(allocated), "eligible": len(eligible),
            "observed": len(eligible) - missing, "missing": missing,
            "unavailable": len(allocated) - len(eligible),
            "bounds": [ratio(total_score + missing, len(eligible)),
                       ratio(total_score + 5 * missing, len(eligible))] if eligible else None,
        }
    b_a_bounds = None
    if all(bounds.get(s, {}).get("bounds") is not None for s in ("A", "B")):
        a, b = bounds["A"]["bounds"], bounds["B"]["bounds"]
        b_a_bounds = [str(Fraction(b[0]) - Fraction(a[1])), str(Fraction(b[1]) - Fraction(a[0]))]
    missing_report = {
        "planned": len(plan_rows), "eligible": sum(r["eligible"] for r in plan_rows),
        "unavailable": sum(r["status"] == "unavailable" for r in plan_rows),
        "observed": len(rating_rows), "missing": sum(r["status"] == "missing" for r in plan_rows),
        "per_system": bounds, "difference_B_minus_A_bounds": b_a_bounds,
    }

    paired_map = defaultdict(dict)
    for row in rating_rows:
        if row["system"] in {"A", "B"}:
            paired_map[(row["material_id"], row["listener_id"], row["question_id"], row["attempt"])][row["system"]] = row
    pairs = []
    per_item_diff = defaultdict(list)
    for key, pair in sorted(paired_map.items()):
        if set(pair) == {"A", "B"}:
            diff = pair["B"]["score"] - pair["A"]["score"]
            per_item_diff[key[0]].append(diff)
            pairs.append({
                "key": f"{key[0]}-{key[1]}-{key[2]}-{key[3]}",
                "material_id": key[0], "listener_id": key[1], "question_id": key[2], "attempt": key[3],
                "A_slot": pair["A"]["slot_id"], "B_slot": pair["B"]["slot_id"], "difference": diff,
            })
    paired = {
        "keys": [p["key"] for p in pairs], "differences": [p["difference"] for p in pairs],
        "pairs": len(pairs), "items": len(per_item_diff),
        "listeners": len({p["listener_id"] for p in pairs}),
        "pair_mean": mean([p["difference"] for p in pairs]),
        "item_mean": mean([Fraction(sum(v), len(v)) for v in per_item_diff.values()]),
        "unmatched_rating_rows": sum(r["system"] in {"A", "B"} for r in rating_rows) - 2 * len(pairs),
    }

    pc = Counter(r["choice"] for r in payload["preferences"])
    available, decisive = pc["A"] + pc["B"] + pc["tie"], pc["A"] + pc["B"]
    preferences = {
        "planned": len(payload["preferences"]), "available": available, "decisive": decisive,
        **{k: pc[k] for k in ("A", "B", "tie", "unavailable")},
        "B_over_available": ratio(pc["B"], available),
        "B_over_decisive": ratio(pc["B"], decisive),
        "B_plus_half_tie_over_available": ratio(2 * pc["B"] + pc["tie"], 2 * available),
    }
    wc = payload["word_error_counts"]
    n = sum(len(r["reference_tokens"]) for r in wc)
    totals = {k: sum(r[k] for r in wc) for k in ("S", "D", "I")}
    nonempty = [r for r in wc if r["reference_tokens"]]
    wer = {
        "reference_tokens": n, **totals, "errors": sum(totals.values()),
        "pooled": ratio(sum(totals.values()), n),
        "nonempty_pooled": ratio(sum(r["S"] + r["D"] + r["I"] for r in nonempty),
                                sum(len(r["reference_tokens"]) for r in nonempty)),
        "nonempty_macro": mean([Fraction(r["S"] + r["D"] + r["I"], len(r["reference_tokens"])) for r in nonempty]),
        "empty_reference_count": len(wc) - len(nonempty),
        "individual": [ratio(r["S"] + r["D"] + r["I"], len(r["reference_tokens"])) for r in wc],
    }
    lat = payload["latency_cases"]
    audible = [r["ttfa_ms"] for r in lat if r["ttfa_ms"] is not None]
    completed = [r["ttfa_ms"] for r in lat if r["status"] == "complete"]
    latency = {
        "planned": len(lat), "with_first_audio": len(audible), "coverage": ratio(len(audible), len(lat)),
        "complete": len(completed), "all_audible_p50_ms": nearest_rank(audible, 1, 2),
        "all_audible_p95_ms": nearest_rank(audible, 19, 20),
        "complete_p50_ms": nearest_rank(completed, 1, 2), "complete_p95_ms": nearest_rank(completed, 19, 20),
        "no_audio": len(lat) - len(audible),
    }
    ac = payload["annotation_case"]
    per_word, union = {}, []
    for r in ac["annotations"]:
        per_word[r["word_id"]] = max(per_word.get(r["word_id"], 0), r["severity"])
    for start, end in sorted((r["start_ms"], r["end_ms"]) for r in ac["annotations"]):
        if union and start <= union[-1][1]:
            union[-1][1] = max(union[-1][1], end)
        else:
            union.append([start, end])
    union_length = sum(end - start for start, end in union)
    severity, categories = Counter(per_word.values()), Counter(r["category"] for r in ac["annotations"])
    annotation = {
        "annotation_events": len(ac["annotations"]), "reviewed_words": len(ac["reviewed_word_ids"]),
        "error_words": len(per_word), "word_error_fraction": ratio(len(per_word), len(ac["reviewed_word_ids"])),
        "max_severity_words": {str(i): severity[i] for i in range(1, 4)},
        "category_counts": {k: categories[k] for k in ("pronunciation", "duration", "content")},
        "union_ms": union, "union_duration_ms": union_length,
        "union_fraction": ratio(union_length, ac["duration_ms"]),
    }
    return {
        "kind": "authored_quality_tables_not_measurements",
        "registry": registry, "first_tts": first_tts, "retry_policy": retry,
        "ratings": ratings, "paired": paired, "missing": missing_report,
        "preferences": preferences, "word_errors": wer, "latency": latency, "annotations": annotation,
        "records": {
            "input_tables": deepcopy(payload), "primary_slots": primary, "selected_tts_attempts": selected,
            "rating_slots": plan_rows, "observed_ratings": rating_rows, "paired_ratings": pairs,
            "annotation_word_max_severity": dict(sorted(per_word.items())),
        },
    }
