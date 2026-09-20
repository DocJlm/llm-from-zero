"""Explicit checks. Structural oracles do not call candidate packing helpers."""
import math
from protocol import EXPECTED_COSTS


CHECK_NAMES = ("fixed_input", "partition_and_alias", "collective_structure",
               "full_state_comparison", "payload_lifetimes", "call_budget",
               "checkpoint_roundtrip", "saved_identity")
# Independently specified coordinate-to-address oracle for this one frozen fixture.
ADDRESS_ORACLE = {
    "E": [[0, 1, 2, 3], [4, 5, None, None]],
    "W": [[6, 7], [8, 9]],
    "b": [[10, 11], [12, None]],
}
PACKED_ORACLE = {"root": [0, 1, 2, 3, 10, 11, 4, 5, None, None, 12, None],
                 "child": [6, 7, 8, 9]}
ADDRESS_PACKED_ORACLE = {
    "root": [(0, "E", 0), (0, "E", 1), (0, "E", 2), (0, "E", 3),
             (0, "b", 0), (0, "b", 1), (1, "E", 0), (1, "E", 1),
             (1, "E", 2), (1, "E", 3), (1, "b", 0), (1, "b", 1)],
    "child": [(0, "W", 0), (0, "W", 1), (1, "W", 0), (1, "W", 1)],
}


def demand(check, label, condition, observed=None):
    row = {"label": label, "passed": bool(condition)}
    if observed is not None:
        row["observed"] = observed
    check["details"].append(row)
    if not condition:
        raise ValueError(label)


def input_contract(fixture, check):
    demand(check, "world_size", fixture["world_size"] == 2)
    demand(check, "shapes", [s["shape"] for s in fixture["canonical_parameters"]] == [[3, 2], [2, 2], [3]])
    demand(check, "canonical coordinates", [j for s in fixture["canonical_parameters"]
                                             for j in s["canonical_indices"]] == list(range(13)))
    count = 0
    for rank, contribution in enumerate(fixture["prescribed_gradient_contributions"]):
        demand(check, "rank order", contribution["rank"] == rank)
        for name, length in (("E_input", 6), ("E_output", 6), ("W", 4), ("b", 3)):
            part = contribution[name]
            demand(check, name + " contribution shape", len(part["numerators"]) == length)
            demand(check, name + " finite rational", part["denominator"] > 0 and
                   all(math.isfinite(x / part["denominator"]) for x in part["numerators"]))
            count += len(part["numerators"])
    demand(check, "38 prescribed contributions", count == 38, count)
    for name in ("p", "m", "v"):
        part = fixture["initial_state"][name]
        demand(check, name + " initial shape and finite", len(part["numerators"]) == 13 and
               part["denominator"] > 0 and all(math.isfinite(x / part["denominator"])
                                               for x in part["numerators"]))
    demand(check, "logical initial step", fixture["initial_state"]["completed_step"] == 2)
    demand(check, "new step", fixture["update"]["new_step"] == 3)


def partition(state, check, prefix="initial"):
    covered = []
    padding = 0
    aliases = []
    valid_per_rank = []
    for rank, owner in enumerate(state["ranks"]):
        count = 0
        same = owner["aliases"]["token_embedding.weight"] is owner["aliases"]["output_head.weight"]
        same = same and owner["aliases"]["token_embedding.weight"] is owner["parameters"]["E"]
        aliases.append(same)
        demand(check, prefix + " real tied is identity", same)
        for name, expected in ADDRESS_ORACLE.items():
            param = owner["parameters"][name]
            demand(check, prefix + " coordinate addresses " + name, param["ids"] == expected[rank])
            n = sum(j is not None for j in expected[rank])
            demand(check, prefix + " state lengths " + name,
                   len(param["p"]) == len(expected[rank]) and len(param["m"]) == len(param["v"]) == n)
            for local, j in enumerate(expected[rank]):
                if j is None:
                    padding += 1
                    demand(check, prefix + " zero padding", param["p"][local] == 0.0)
                else:
                    covered.append(j)
                    count += 1
        valid_per_rank.append(count)
    demand(check, prefix + " unique coordinate coverage", sorted(covered) == list(range(13)))
    demand(check, prefix + " valid and padded counts", valid_per_rank == [8, 5] and padding == 3)
    return aliases


def collectives(fixture, operations, reference, check):
    expected_order = [("all_gather", "root"), ("all_gather", "child"),
                      ("all_gather", "child"), ("mean_reduce_scatter", "child"),
                      ("mean_reduce_scatter", "root")]
    demand(check, "collective order", [(r["kind"], r["group"]) for r in operations] == expected_order)
    demand(check, "three AG phases", [r["phase"] for r in operations if r["kind"] == "all_gather"] ==
           ["forward", "forward", "backward"])
    initial = fixture["initial_state"]["p"]
    for operation in operations:
        group = operation["group"]
        coordinates = PACKED_ORACLE[group]
        demand(check, "completed collective", operation["complete"] is True)
        demand(check, "packed global coordinates", [a["coordinate"] for a in operation["layout"]] == coordinates)
        addresses = [(a["parameter_owner"], a["parameter"], a["local_slot"]) for a in operation["layout"]]
        demand(check, "coordinate owner plus local address", addresses == ADDRESS_PACKED_ORACLE[group])
        for rank, output in enumerate(operation["outputs"]):
            demand(check, "rank output complete", output["rank"] == rank and output["complete"] is True)
            if operation["kind"] == "all_gather":
                expected = [0.0 if j is None else initial["numerators"][j] / initial["denominator"]
                            for j in coordinates]
                demand(check, "AG all slots from canonical initial input", output["values"] == expected)
            else:
                size = len(coordinates) // 2
                ids = coordinates[rank * size:(rank + 1) * size]
                expected = [0.0 if j is None else reference["g"][j] for j in ids]
                demand(check, "RS owner coordinate slice", output["coordinates"] == ids)
                demand(check, "RS mean plus zero padding", output["values"] == expected)
        if operation["kind"] == "mean_reduce_scatter":
            for rank, entry in enumerate(operation["inputs"]):
                expected = [0.0 if j is None else reference["gradient_rows"][j]["rank_values"][rank]
                            for j in coordinates]
                demand(check, "RS each rank input address/value", entry["values"] == expected)


def compare_states(fixture, state, reference, rows, check):
    # Read candidate results by coordinate; never recompute candidate or reference update.
    candidate = {key: [None] * 13 for key in ("g", "p", "m", "v")}
    for row in state["update_rows"]:
        j = row["coordinate"]
        demand(check, "one completed update per coordinate", row["complete"] and candidate["g"][j] is None)
        candidate["g"][j] = row["gradient"]
    for owner in state["ranks"]:
        for parameter in owner["parameters"].values():
            for local, j in enumerate(parameter["ids"]):
                if j is None:
                    continue
                for key in ("p", "m", "v"):
                    demand(check, "actual owner state unique coordinate", candidate[key][j] is None)
                    candidate[key][j] = parameter[key][local]
    atol = fixture["comparison"]["absolute_tolerance"]
    rtol = fixture["comparison"]["relative_tolerance"]
    for key in ("g", "p", "m", "v"):
        for j, actual in enumerate(candidate[key]):
            expected = reference[key][j]
            row = {"field": key, "coordinate": j, "candidate": actual, "reference": expected,
                   "passed": False}
            rows.append(row)
            demand(check, "finite comparison inputs", actual is not None and
                   math.isfinite(actual) and math.isfinite(expected))
            row["absolute_error"] = abs(actual - expected)
            row["allowed_error"] = atol + rtol * abs(expected)
            row["passed"] = row["absolute_error"] <= row["allowed_error"]
            demand(check, key + " coordinate " + str(j), row["passed"])
    demand(check, "52 compared values", len(rows) == 52)
    check["max_absolute_error"] = max(row["absolute_error"] for row in rows)
    demand(check, "final logical step", state["step"] == reference["step"] == 3)


def payload(ledger, check):
    # Independent replay of events, rather than trusting the recorded live totals.
    live, all_ids, cursor = {}, set(), 0
    peaks = [0, 0]
    for snap in ledger["snapshots"]:
        while cursor < snap["after_events"]:
            event = ledger["events"][cursor]
            identity = event["storage_id"]
            if event["action"] == "allocate":
                demand(check, "never reused storage identity", identity not in all_ids)
                all_ids.add(identity)
                live[identity] = {k: v for k, v in event.items() if k != "action"}
            else:
                demand(check, "release currently live buffer", identity in live)
                del live[identity]
            cursor += 1
        expected_live = {row["storage_id"]: row for row in snap["live"]}
        demand(check, "live snapshot has no duplicated IDs", len(expected_live) == len(snap["live"]))
        demand(check, "event replay matches live snapshot", expected_live == live)
        sizes = [sum(row["slots"] * 8 for row in live.values() if row["rank"] == r) for r in range(2)]
        demand(check, "snapshot payload bytes", snap["bytes_per_rank"] == sizes)
        peaks = [max(peaks[r], sizes[r]) for r in range(2)]
        labels = {item["label"] for item in live.values()}
        if snap["phase"] in ("child_forward_released", "child_ag_backward"):
            demand(check, "root retained across child", "root_ag_forward" in labels)
        if snap["phase"] == "child_forward_released":
            demand(check, "child forward full parameters released", "child_ag_forward" not in labels)
        if snap["phase"] == "root_rs_input_and_output":
            demand(check, "RS peak buffers", {"child_gradient", "root_rs_input", "root_gradient"} <= labels
                   and not any("_ag_" in label for label in labels))
    demand(check, "all events replayed", cursor == len(ledger["events"]))
    demand(check, "baseline payload", ledger["snapshots"][0]["bytes_per_rank"] == [192, 144])
    demand(check, "declared model peak", peaks == [352, 304], peaks)
    demand(check, "final payload returns to state only", ledger["snapshots"][-1]["bytes_per_rank"] == [192, 144])
    check["replayed_peak_bytes"] = peaks
    check["not_device_or_python_memory"] = True


def budget(costs, check):
    demand(check, "exact cost fields", set(costs) == set(EXPECTED_COSTS))
    for key, expected in EXPECTED_COSTS.items():
        demand(check, key + " attempts and completions",
               costs[key] == {"attempted": expected, "completed": expected}, dict(costs[key]))
