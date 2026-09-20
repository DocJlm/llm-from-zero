"""Saved-array equivalence and explicit ownership checks; no extra F/B."""
import math

NAMES = ("input_contract", "mlp_equivalence", "mlp_ownership", "attention_equivalence",
         "context_ownership", "call_budget", "storage_identity")


def demand(check, label, passed, observed=None):
    row = {"label": label, "passed": bool(passed)}
    if observed is not None:
        row["observed"] = observed
    check["details"].append(row)
    if not passed:
        raise ValueError(label)


def shape(value):
    if not isinstance(value, list):
        return []
    if not value:
        return [0]
    inner = shape(value[0])
    if any(shape(v) != inner for v in value):
        raise ValueError("Ragged saved array")
    return [len(value)] + inner


def leaves(value, prefix=()):
    if isinstance(value, list):
        for i, child in enumerate(value):
            yield from leaves(child, prefix + (i,))
    else:
        yield prefix, value


def inputs(fixture, check):
    expected_mlp = {"X": [4, 2], "A": [2, 4], "a": [4], "B": [4, 2],
                    "c": [2], "upstream_numerator": [4, 2]}
    for name, expected in expected_mlp.items():
        values = fixture["mlp"][name]
        demand(check, "MLP " + name + " shape", shape(values) == expected)
        demand(check, "MLP finite " + name, all(math.isfinite(v) for _, v in leaves(values)))
    for name in ("Q", "K", "V", "upstream_numerator"):
        values = fixture["context_attention"][name]
        demand(check, "attention " + name + " shape", shape(values) == [4, 2])
        demand(check, "attention finite " + name, all(math.isfinite(v) for _, v in leaves(values)))
    for key in ("feature_indices", "sp_token_indices"):
        demand(check, "fixed " + key, fixture["mlp"][key] == {"0": [0, 1], "1": [2, 3]})
    demand(check, "fixed context ownership", fixture["context_attention"]["owner_global_positions"] ==
           {"0": [0, 1], "1": [2, 3]})
    demand(check, "global loss denominator", fixture["numeric_contract"]["token_count"] == 4)


def compare_array(actual, reference, label, fixture, rows, check):
    demand(check, label + " shape", shape(actual) == shape(reference))
    targets = dict(leaves(reference))
    for coordinate, value in leaves(actual):
        expected = targets[coordinate]
        row = {"field": label, "coordinate": list(coordinate), "candidate": value,
               "reference": expected, "passed": False}
        rows.append(row)
        demand(check, label + " finite", math.isfinite(value) and math.isfinite(expected))
        row["absolute_error"] = abs(value - expected)
        row["allowed_error"] = fixture["numeric_contract"]["atol"] + fixture["numeric_contract"]["rtol"] * abs(expected)
        row["passed"] = row["absolute_error"] <= row["allowed_error"]
        demand(check, label + str(coordinate), row["passed"])


def mlp_equivalence(fixture, paths, rows, check):
    reference = paths["mlp_dense"]
    start = len(rows)
    for name in ("mlp_tp", "mlp_tp_sp"):
        candidate = paths[name]
        for field in ("U", "H", "Z", "L"):
            compare_array(candidate["forward"][field], reference["forward"][field],
                          name + "/" + field, fixture, rows, check)
        for field in ("X", "A", "a", "B", "c"):
            compare_array(candidate["backward"]["gradients"][field], reference["backward"]["gradients"][field],
                          name + "/d" + field, fixture, rows, check)
    demand(check, "142 MLP values", len(rows) - start == 142)
    check["max_absolute_error"] = max(r["absolute_error"] for r in rows[start:])


def mlp_ownership(fixture, paths, check):
    f = fixture["mlp"]
    for path_name in ("mlp_tp", "mlp_tp_sp"):
        forward, backward = paths[path_name]["forward"], paths[path_name]["backward"]
        coverage = {"A": [], "a": [], "B": []}
        physical = 0
        for rank, owner in enumerate(forward["owners"]):
            features = [0, 1] if rank == 0 else [2, 3]
            demand(check, "feature owner rank/indices", owner["rank"] == rank and owner["feature_indices"] == features)
            demand(check, "A columns", owner["A"] == [[row[j] for j in features] for row in f["A"]])
            demand(check, "a entries", owner["a"] == [f["a"][j] for j in features])
            demand(check, "B rows", owner["B"] == [f["B"][j] for j in features])
            demand(check, "c replicated values", owner["c_replica"] == f["c"])
            coverage["A"].extend((i, j) for i in range(2) for j in features)
            coverage["a"].extend(features)
            coverage["B"].extend((j, k) for j in features for k in range(2))
            physical += sum(1 for name in ("A", "a", "B", "c_replica") for _ in leaves(owner[name]))
        demand(check, "unique A coordinates", sorted(coverage["A"]) == [(i, j) for i in range(2) for j in range(4)])
        demand(check, "unique a coordinates", sorted(coverage["a"]) == list(range(4)))
        demand(check, "unique B coordinates", sorted(coverage["B"]) == [(j, k) for j in range(4) for k in range(2)])
        demand(check, "22 logical vs 24 stored scalars", sum(map(len, coverage.values())) + 2 == 22 and physical == 24)
        demand(check, "c physical copies are distinct objects", forward["owners"][0]["c_replica"] is not
               forward["owners"][1]["c_replica"])
        for i in range(4):
            for j in range(2):
                partial = sum(owner["Z_partial"][i][j] for owner in forward["owners"])
                demand(check, "sum contributions then one c", forward["partial_sum"][i][j] == partial and
                       forward["Z"][i][j] == partial + f["c"][j])
                demand(check, "sum feature contributions to dX", backward["gradients"]["X"][i][j] ==
                       sum(owner["dX_partial"][i][j] for owner in backward["owners"]))
        demand(check, "dZ uses global denominator", backward["dZ_used"] ==
               [[v / 4.0 for v in row] for row in f["upstream_numerator"]])
        if path_name == "mlp_tp":
            demand(check, "one logical replicated loss", forward["logical_loss_copies_counted"] == 1)
            demand(check, "replicated inputs", forward["replicated_inputs"] == [f["X"], f["X"]])
            demand(check, "replicated outputs", forward["replicated_outputs"] == [forward["Z"], forward["Z"]])
            demand(check, "replicated c gradient not added twice", all(part["dc"] == backward["gradients"]["c"]
                                                                     for part in backward["c_partials"]))
        else:
            demand(check, "SP X gather global order", [(e["source_owner"], e["global_row"]) for e in forward["input_ag"]]
                   == [(0, 0), (0, 1), (1, 2), (1, 3)] and forward["X_used"] == f["X"])
            demand(check, "SP upstream gather order", [(e["source_owner"], e["global_row"]) for e in backward["upstream_ag"]]
                   == [(0, 0), (0, 1), (1, 2), (1, 3)])
            for rank, positions in enumerate(([0, 1], [2, 3])):
                for source, key, global_values in ((forward["output_shards"], "Z", forward["Z"]),
                                                   (backward["input_gradient_shards"], "dX", backward["gradients"]["X"])):
                    demand(check, "SP exact owned rows", source[rank]["rank"] == rank and
                           source[rank]["global_rows"] == positions and source[rank][key] == [global_values[i] for i in positions])
            expected = f["expected_bias_gradient_paper_arithmetic"]
            demand(check, "SP dc rank0", backward["c_partials"][0]["dc"] == expected["sp_rank0"])
            demand(check, "SP dc rank1", backward["c_partials"][1]["dc"] == expected["sp_rank1"])
            demand(check, "SP SUM dc", backward["gradients"]["c"] == expected["full_sum"])
            demand(check, "SP sum local global-denominator losses", forward["L"] ==
                   sum(shard["local_loss"] for shard in forward["output_shards"]))


def attention_equivalence(fixture, paths, rows, check):
    candidate, reference = paths["attention_cp"], paths["attention_dense"]
    start = len(rows)
    for field in ("raw_scores", "P", "O", "L"):
        compare_array(candidate["forward"][field], reference["forward"][field],
                      "attention_cp/" + field, fixture, rows, check)
    for field in ("Q", "K", "V"):
        compare_array(candidate["backward"]["gradients"][field], reference["backward"]["gradients"][field],
                      "attention_cp/d" + field, fixture, rows, check)
    demand(check, "65 attention values", len(rows) - start == 65)
    check["max_absolute_error"] = max(r["absolute_error"] for r in rows[start:])


def context_ownership(fixture, paths, check):
    f = fixture["context_attention"]
    forward, backward = paths["attention_cp"]["forward"], paths["attention_cp"]["backward"]
    expected_mask = [[k <= q for k in range(4)] for q in range(4)]
    demand(check, "global causal mask", forward["mask"] == expected_mask == paths["attention_dense"]["forward"]["mask"])
    demand(check, "10 legal positions", sum(sum(row) for row in forward["mask"]) == 10)
    demand(check, "KV owner/global ordering", [(e["source_owner"], e["global_position"]) for e in forward["kv_gather"]]
           == [(0, 0), (0, 1), (1, 2), (1, 3)])
    demand(check, "complete KV coordinates", [e["K"] for e in forward["kv_gather"]] == f["K"] and
           [e["V"] for e in forward["kv_gather"]] == f["V"])
    seen = []
    for rank, positions in enumerate(([0, 1], [2, 3])):
        owner, gradient = forward["owners"][rank], backward["owners"][rank]
        demand(check, "query owner/global positions", owner["rank"] == rank and owner["global_positions"] == positions)
        demand(check, "query input rows", owner["Q"] == [f["Q"][i] for i in positions])
        demand(check, "local Q gradient rows", gradient["dQ"] == [backward["gradients"]["Q"][i] for i in positions])
        seen.extend(positions)
        restored = backward["kv_gradient_shards"][rank]
        demand(check, "KV gradients returned to original owner", restored["rank"] == rank and restored["global_positions"] == positions)
        for key in ("K", "V"):
            demand(check, "KV owned gradient values", restored["d" + key] == [backward["gradients"][key][i] for i in positions])
            demand(check, "partial gradient full global shape", shape(gradient["d" + key + "_partial"]) == [4, 2])
    demand(check, "every query exactly once", seen == list(range(4)))
    for i in range(4):
        demand(check, "normalized saved probabilities", abs(sum(forward["P"][i]) - 1.0) <= 1e-12)
        for j in range(4):
            if not expected_mask[i][j]:
                demand(check, "masked mass zero", forward["P"][i][j] == 0.0)
        for key in ("K", "V"):
            for j in range(2):
                demand(check, "SUM query-owner contributions", backward["gradients"][key][i][j] ==
                       sum(owner["d" + key + "_partial"][i][j] for owner in backward["owners"]))
    demand(check, "remote diagnostic coordinates", [(row["query"], row["query_owner"], row["remote_key_owner"], row["keys"])
           for row in forward["remote_allowed_mass"]] == [(2, 1, 0, [0, 1]), (3, 1, 0, [0, 1])])
    demand(check, "remote mass from saved P", all(row["mass"] > 0.0 and row["mass"] ==
           sum(forward["P"][row["query"]][j] for j in row["keys"]) for row in forward["remote_allowed_mass"]))


def budget(paths, costs, check):
    totals = {"reference_forward": 0, "reference_backward": 0, "candidate_forward": 0, "candidate_backward": 0}
    for path in paths.values():
        for phase in ("forward", "backward"):
            demand(check, path["id"] + " " + phase, path["calls"][phase] == {"attempted": 1, "completed": 1})
            totals[path["kind"] + "_" + phase] += path["calls"][phase]["completed"]
    demand(check, "5F5B by path category", totals == {"reference_forward": 2, "reference_backward": 2,
                                                     "candidate_forward": 3, "candidate_backward": 3}, totals)
    demand(check, "two autograd calls", costs["autograd"] == {"attempted": 2, "completed": 2})
    for name, expected in (("sqrt", 5), ("erf", 32), ("exp", 42)):
        demand(check, "candidate " + name + " calls", costs["candidate_scalar_math"][name] ==
               {"attempted": expected, "completed": expected})
    demand(check, "no extra workload", all(value == 0 for value in costs["zero_work"].values()))
