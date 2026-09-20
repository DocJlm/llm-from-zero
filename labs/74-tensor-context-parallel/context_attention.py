"""Local query owners with complete logical KV, not a ring or a memory optimization."""
from scalar_ops import (matmul, matrix_sum, special, transpose,
                        upstream, zeros)


def forward(fixture, sink, costs):
    n = fixture["sequence_length"]
    sink.update({"kv_sources": [], "kv_gather": [], "owners": [],
                 "raw_scores": zeros(n, n), "P": zeros(n, n), "O": zeros(n, 2),
                 "mask": [[False] * n for _ in range(n)]})
    for rank in range(2):
        positions = fixture["owner_global_positions"][str(rank)]
        source = {"rank": rank, "global_positions": list(positions),
                  "K": [list(fixture["K"][i]) for i in positions],
                  "V": [list(fixture["V"][i]) for i in positions]}
        sink["kv_sources"].append(source)
        for i, k, v in zip(positions, source["K"], source["V"]):
            sink["kv_gather"].append({"source_owner": rank, "global_position": i,
                                      "K": list(k), "V": list(v)})
    k_all = [entry["K"] for entry in sink["kv_gather"]]
    v_all = [entry["V"] for entry in sink["kv_gather"]]
    sink["scale"] = 1.0 / special("sqrt", float(fixture["head_width"]), costs)
    for rank in range(2):
        positions = fixture["owner_global_positions"][str(rank)]
        owner = {"rank": rank, "global_positions": list(positions), "complete": False,
                 "Q": [list(fixture["Q"][i]) for i in positions],
                 "K_all": [list(row) for row in k_all], "V_all": [list(row) for row in v_all],
                 "mask": [], "row_max": [], "exp_shifted": [], "normalizer": [], "P": []}
        sink["owners"].append(owner)
        raw = matmul(owner["Q"], transpose(k_all), owner, "raw_scores")
        owner["raw_scores_complete"] = False  # Scaling and masked rows are still being filled.
        for local, position in enumerate(positions):
            for j in range(n):
                raw[local][j] *= sink["scale"]
            mask = [entry["global_position"] <= position for entry in sink["kv_gather"]]
            owner["mask"].append(mask)
            maximum = max(raw[local][j] for j in range(n) if mask[j])
            owner["row_max"].append(maximum)
            exponentials = [0.0] * n
            owner["exp_shifted"].append(exponentials)
            for j in range(n):
                if mask[j]:
                    exponentials[j] = special("exp", raw[local][j] - maximum, costs)
            total = sum(exponentials)
            owner["normalizer"].append(total)
            probabilities = [value / total for value in exponentials]
            owner["P"].append(probabilities)
            sink["raw_scores"][position] = list(raw[local])
            sink["mask"][position] = list(mask)
            sink["P"][position] = list(probabilities)
        owner["raw_scores_complete"] = True
        output = matmul(owner["P"], v_all, owner, "O")
        for position, row in zip(positions, output):
            sink["O"][position] = list(row)
        owner["local_loss"] = sum(value * fixture["upstream_numerator"][position][j]
                                  for position, row in zip(positions, output)
                                  for j, value in enumerate(row)) / n
        owner["complete"] = True
    sink["L"] = sum(owner["local_loss"] for owner in sink["owners"])
    # Diagnostic uses saved P only; there is no third attention forward.
    sink["remote_allowed_mass"] = [{"query": i, "query_owner": 1, "remote_key_owner": 0,
                                     "keys": [0, 1], "mass": sum(sink["P"][i][j] for j in (0, 1))}
                                    for i in fixture["owner_global_positions"]["1"]]


def backward(fixture, forward_sink, sink, costs):
    n = fixture["sequence_length"]
    sink.update({"owners": [], "kv_gradient_shards": [], "gradients": {"Q": zeros(n, 2)}})
    full_upstream = upstream(fixture["upstream_numerator"], n)
    sink["dO"] = full_upstream
    for source in forward_sink["owners"]:
        positions = source["global_positions"]
        owner = {"rank": source["rank"], "global_positions": list(positions), "complete": False,
                 "dO": [list(full_upstream[i]) for i in positions], "row_dot": [], "E": []}
        sink["owners"].append(owner)
        d = matmul(owner["dO"], transpose(source["V_all"]), owner, "D")
        for local, probabilities in enumerate(source["P"]):
            dot = sum(p * value for p, value in zip(probabilities, d[local]))
            owner["row_dot"].append(dot)
            owner["E"].append([p * (value - dot) for p, value in zip(probabilities, d[local])])
        dq = matmul(owner["E"], source["K_all"], owner, "dQ")
        dk = matmul(transpose(owner["E"]), source["Q"], owner, "dK_partial")
        matmul(transpose(source["P"]), owner["dO"], owner, "dV_partial")
        for local, position in enumerate(positions):
            for j in range(2):
                dq[local][j] *= forward_sink["scale"]
            sink["gradients"]["Q"][position] = list(dq[local])
        for row in dk:
            for j in range(2):
                row[j] *= forward_sink["scale"]
        owner["complete"] = True
    for key in ("K", "V"):
        total = matrix_sum([owner["d" + key + "_partial"] for owner in sink["owners"]],
                           sink, "d" + key + "_sum")
        sink["gradients"][key] = total
    for rank in range(2):
        positions = fixture["owner_global_positions"][str(rank)]
        sink["kv_gradient_shards"].append({"rank": rank, "global_positions": list(positions),
            "dK": [list(sink["gradients"]["K"][i]) for i in positions],
            "dV": [list(sink["gradients"]["V"][i]) for i in positions]})
