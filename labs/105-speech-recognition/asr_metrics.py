"""Original unit-cost edit alignment and explicit corpus/coverage policies."""
import math


def align_units(reference, hypothesis, max_cells=1_000_000):
    for units in (reference, hypothesis):
        if not isinstance(units, (list, tuple)) or any(not isinstance(x, str) or not x for x in units):
            raise ValueError("Use a list/tuple of nonempty unit strings, not a text string")
    if type(max_cells) is not int or max_cells <= 0:
        raise ValueError("max_cells must be a positive non-bool integer")
    n, m = len(reference), len(hypothesis)
    if (n + 1) * (m + 1) > max_cells:
        raise ValueError("This alignment exceeds the explicit teaching cell budget")
    grid = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        grid[i][0] = i
    for j in range(m + 1):
        grid[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            grid[i][j] = min(grid[i - 1][j - 1] + (reference[i - 1] != hypothesis[j - 1]),
                             grid[i - 1][j] + 1, grid[i][j - 1] + 1)
    script = []
    i, j = n, m
    while i or j:
        if i and j and reference[i - 1] == hypothesis[j - 1] and grid[i][j] == grid[i - 1][j - 1]:
            op, ri, hj = "equal", i - 1, j - 1
            i, j = i - 1, j - 1
        elif i and j and grid[i][j] == grid[i - 1][j - 1] + 1:
            op, ri, hj = "substitute", i - 1, j - 1
            i, j = i - 1, j - 1
        elif i and grid[i][j] == grid[i - 1][j] + 1:
            op, ri, hj = "delete", i - 1, None
            i -= 1
        else:
            assert j and grid[i][j] == grid[i][j - 1] + 1
            op, ri, hj = "insert", None, j - 1
            j -= 1
        script.append({"op": op, "reference_index": ri, "hypothesis_index": hj,
                       "reference_unit": None if ri is None else reference[ri],
                       "hypothesis_unit": None if hj is None else hypothesis[hj]})
    script.reverse()
    counts = {key: sum(s["op"] == op for s in script) for key, op in
              [("S", "substitute"), ("D", "delete"), ("I", "insert"), ("equal", "equal")]}
    return {"N": n, "hypothesis_units": m, **counts, "distance": grid[n][m],
            "rate": grid[n][m] / n if n else None, "grid": grid, "script": script,
            "tie_order": ["equal", "substitute", "delete", "insert"]}


def corpus_score(comparisons):
    alignments = [c["alignment"] for c in comparisons]
    total = {k: sum(a[k] for a in alignments) for k in ["N", "S", "D", "I", "distance"]}
    rates = [a["rate"] for a in alignments if a["N"] > 0]
    return {**total, "rows": len(alignments),
            "rate": total["distance"] / total["N"] if total["N"] else None,
            "macro_nonempty_reference_rate": sum(rates) / len(rates) if rates else None,
            "macro_denominator_rows": len(rates),
            "empty_reference_rows": sum(a["N"] == 0 for a in alignments),
            "empty_reference_insertions": sum(a["I"] for a in alignments if a["N"] == 0)}


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def evaluate_manifest(manifest, attempts, condition, compare, policy="first_success", missing_penalty=False):
    if policy not in ("first_success", "last_success"):
        raise ValueError("Selection policy must be explicit first_success or last_success")
    if not isinstance(condition, str) or not condition:
        raise ValueError("A nonempty condition name is required")
    if not isinstance(manifest, list) or not isinstance(attempts, list):
        raise ValueError("Manifest and attempts must be lists")
    items = {}
    for item in manifest:
        name = item.get("id")
        if not isinstance(name, str) or not name or name in items:
            raise ValueError("Manifest IDs must be unique nonempty strings")
        if not isinstance(item.get("reference"), str):
            raise ValueError("Each reference must be a string, including explicit empty references")
        duration = item.get("duration_ms")
        if type(duration) is not int or duration < 0:
            raise ValueError("duration_ms must be a nonnegative non-bool integer")
        items[name] = item
    seen, grouped = set(), {name: [] for name in items}
    for attempt in attempts:
        name, number, status = attempt.get("id"), attempt.get("attempt"), attempt.get("status")
        if not isinstance(name, str) or name not in items:
            raise ValueError("Attempt refers to an unknown manifest ID")
        if attempt.get("condition") != condition:
            raise ValueError("Mixed or unspecified condition")
        if type(number) is not int or number <= 0:
            raise ValueError("Attempt number must be a positive non-bool integer")
        key = (condition, name, number)
        if key in seen:
            raise ValueError("Duplicate condition/item/attempt identity")
        seen.add(key)
        if status == "ok":
            if not isinstance(attempt.get("hypothesis"), str):
                raise ValueError("Successful attempts require a string hypothesis")
        elif status == "error":
            if "hypothesis" in attempt or not isinstance(attempt.get("error_code"), str) or not attempt["error_code"]:
                raise ValueError("Failed attempts need an error_code and must not contain a hypothesis")
        else:
            raise ValueError("Unknown attempt status")
        grouped[name].append(attempt)
    # Selection depends only on status and attempt number, never reference accuracy.
    selected = {}
    for name, records in grouped.items():
        successes = sorted((r for r in records if r["status"] == "ok"), key=lambda r: r["attempt"])
        if successes:
            selected[name] = successes[0 if policy == "first_success" else -1]
    rows, comparisons, all_reference_units = [], [], 0
    for name, item in items.items():
        reference_count = compare(item["reference"], "")["alignment"]["N"]
        all_reference_units += reference_count
        record = selected.get(name)
        comparison = compare(item["reference"], record["hypothesis"]) if record is not None else None
        if comparison is not None:
            comparisons.append(comparison)
        rows.append({"id": name, "reference": item["reference"], "duration_ms": item["duration_ms"],
                     "state": "scored" if record is not None else ("failed" if grouped[name] else "missing"),
                     "selected_attempt": None if record is None else record["attempt"],
                     "hypothesis": None if record is None else record["hypothesis"], "comparison": comparison})
    subset = corpus_score(comparisons)
    duration_total = sum(x["duration_ms"] for x in manifest)
    duration_scored = sum(x["duration_ms"] for x in rows if x["state"] == "scored")
    complete = len(selected) == len(items)
    output = {"condition": condition, "selection_policy": policy, "all_attempts": attempts,
              "rows": rows, "scored_subset": subset,
              "coverage": {"scored_items": len(selected), "manifest_items": len(items),
                           "item_fraction": fraction(len(selected), len(items)),
                           "scored_duration_ms": duration_scored, "manifest_duration_ms": duration_total,
                           "duration_fraction": fraction(duration_scored, duration_total),
                           "scored_reference_units": subset["N"], "manifest_reference_units": all_reference_units,
                           "reference_unit_fraction": fraction(subset["N"], all_reference_units)},
              "complete_manifest": complete, "full_manifest_score": subset if complete else None}
    if missing_penalty:
        hypothetical = [compare(item["reference"], selected[name]["hypothesis"] if name in selected else "")
                        for name, item in items.items()]
        output["explicit_missing_as_empty_policy"] = {
            "assumed_empty_ids": [name for name in items if name not in selected],
            "not_observed_model_outputs": True, "score": corpus_score(hypothetical)}
    return output


def validate_interval(start, end):
    if any(type(x) not in (int, float) or not math.isfinite(x) or x < 0 for x in (start, end)) or end < start:
        raise ValueError("Intervals require finite nonnegative times with end >= start")


def boundary_errors(reference, hypothesis, tolerance=.2):
    if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Tolerance must be finite and nonnegative")
    def index(rows):
        values = {}
        for row in rows:
            name = row.get("id")
            if not isinstance(name, str) or not name or name in values or not isinstance(row.get("word"), str):
                raise ValueError("Word IDs must be unique with string text")
            validate_interval(row.get("start"), row.get("end"))
            values[name] = row
        return values
    refs, hyps = index(reference), index(hypothesis)
    if not set(hyps) <= set(refs):
        raise ValueError("Unknown pre-matched word ID")
    rows, errors = [], []
    for name, ref in refs.items():
        if name not in hyps:
            continue
        hyp = hyps[name]
        delta = [hyp[k] - ref[k] for k in ("start", "end")]
        errors.extend(abs(x) for x in delta)
        intersection = max(0., min(ref["end"], hyp["end"]) - max(ref["start"], hyp["start"]))
        union = (ref["end"] - ref["start"]) + (hyp["end"] - hyp["start"]) - intersection
        rows.append({"id": name, "text_equal": ref["word"] == hyp["word"],
                     "signed_boundary_errors_seconds": delta, "intersection": intersection,
                     "union": union, "iou": intersection / union if union else None})
    return {"matching_policy": "author supplied IDs; no automatic word matching", "rows": rows,
            "matched_words": len(rows), "reference_words": len(refs), "coverage": fraction(len(rows), len(refs)),
            "boundary_count": len(errors), "mean_absolute_error_seconds": sum(errors) / len(errors) if errors else None,
            "max_absolute_error_seconds": max(errors) if errors else None,
            "tolerance_seconds": tolerance, "boundaries_within_tolerance": sum(x <= tolerance for x in errors)}


def summarize_intervals(intervals):
    for start, end in intervals:
        validate_interval(start, end)
    merged = []
    for start, end in sorted(intervals):
        if end == start:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    total = sum(end - start for start, end in intervals)
    union = sum(end - start for start, end in merged)
    return {"input_intervals": intervals, "sum_duration": total, "union_intervals": merged,
            "union_duration": union, "repeated_duration": total - union}
