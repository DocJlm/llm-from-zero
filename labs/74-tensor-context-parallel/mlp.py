"""One fixed MLP: feature TP, optionally with a token-sharded SP boundary."""
import math
from scalar_ops import (gelu_backward, gelu_forward, linear_loss, matmul, matrix_sum,
                        row_sum, special, transpose, upstream, zeros)


def forward(fixture, mode, sink, costs):
    sink.update({"mode": mode, "owners": [], "token_input_shards": [],
                 "input_ag": [], "output_shards": []})
    n = fixture["n"]
    if mode == "tp_sp":
        for rank in range(2):
            rows = fixture["sp_token_indices"][str(rank)]
            sink["token_input_shards"].append({"rank": rank, "global_rows": list(rows),
                                              "X": [list(fixture["X"][i]) for i in rows]})
        for shard in sink["token_input_shards"]:
            for position, row in zip(shard["global_rows"], shard["X"]):
                sink["input_ag"].append({"source_owner": shard["rank"], "global_row": position,
                                         "values": list(row)})
        x = [list(entry["values"]) for entry in sink["input_ag"]]
    else:
        x = [list(row) for row in fixture["X"]]
        sink["replicated_inputs"] = [[list(row) for row in x] for _ in range(2)]
    sink["X_used"] = x
    sqrt_two = special("sqrt", 2.0, costs)
    for rank in range(2):
        indices = fixture["feature_indices"][str(rank)]
        owner = {"rank": rank, "feature_indices": list(indices), "complete": False,
                 "A": [[row[j] for j in indices] for row in fixture["A"]],
                 "a": [fixture["a"][j] for j in indices],
                 "B": [list(fixture["B"][j]) for j in indices], "c_replica": list(fixture["c"])}
        sink["owners"].append(owner)
        product = matmul(x, owner["A"], owner, "XA")
        owner["U"] = [[value + owner["a"][j] for j, value in enumerate(row)] for row in product]
        gelu_forward(owner["U"], owner, sqrt_two, costs)
        matmul(owner["H"], owner["B"], owner, "Z_partial")
        owner["complete"] = True
    partial_sum = matrix_sum([owner["Z_partial"] for owner in sink["owners"]], sink, "partial_sum")
    sink["U"], sink["H"] = zeros(n, 4), zeros(n, 4)
    for owner in sink["owners"]:
        for local, global_feature in enumerate(owner["feature_indices"]):
            for i in range(n):
                sink["U"][i][global_feature] = owner["U"][i][local]
                sink["H"][i][global_feature] = owner["H"][i][local]
    if mode == "tp_sp":
        sink["Z"] = zeros(n, 2)
        for rank in range(2):
            rows = fixture["sp_token_indices"][str(rank)]
            shard = {"rank": rank, "global_rows": list(rows), "rs_partial_sum": [], "Z": []}
            sink["output_shards"].append(shard)
            for i in rows:
                shard["rs_partial_sum"].append(list(partial_sum[i]))
                values = [partial_sum[i][j] + sink["owners"][rank]["c_replica"][j] for j in range(2)]
                shard["Z"].append(values)
                sink["Z"][i] = list(values)
            shard["local_loss"] = sum(value * fixture["upstream_numerator"][i][j]
                                      for i, values in zip(rows, shard["Z"])
                                      for j, value in enumerate(values)) / n
        sink["L"] = sum(shard["local_loss"] for shard in sink["output_shards"])
    else:
        sink["Z"] = [[value + sink["owners"][0]["c_replica"][j] for j, value in enumerate(row)]
                     for row in partial_sum]
        sink["replicated_outputs"] = [[list(row) for row in sink["Z"]] for _ in range(2)]
        sink["L"] = linear_loss(sink["Z"], fixture["upstream_numerator"], n)
        sink["logical_loss_copies_counted"] = 1


def backward(fixture, forward_sink, sink, costs):
    mode = forward_sink["mode"]
    sink.update({"owners": [], "upstream_shards": [], "upstream_ag": [],
                 "input_gradient_shards": [], "c_partials": []})
    g = upstream(fixture["upstream_numerator"], fixture["n"])
    if mode == "tp_sp":
        for rank in range(2):
            rows = fixture["sp_token_indices"][str(rank)]
            shard = {"rank": rank, "global_rows": list(rows), "dZ": [list(g[i]) for i in rows]}
            sink["upstream_shards"].append(shard)
            for position, row in zip(rows, shard["dZ"]):
                sink["upstream_ag"].append({"source_owner": rank, "global_row": position, "values": list(row)})
        g = [list(entry["values"]) for entry in sink["upstream_ag"]]
    sink["dZ_used"] = g
    normalizer = special("sqrt", 2.0 * math.pi, costs)
    for source in forward_sink["owners"]:
        owner = {"rank": source["rank"], "feature_indices": list(source["feature_indices"]), "complete": False}
        sink["owners"].append(owner)
        matmul(transpose(source["H"]), g, owner, "dB")
        dh = matmul(g, transpose(source["B"]), owner, "dH")
        gelu_backward(source["U"], source["cdf"], dh, owner, normalizer, costs)
        matmul(transpose(forward_sink["X_used"]), owner["dU"], owner, "dA")
        owner["da"] = row_sum(owner["dU"])
        matmul(owner["dU"], transpose(source["A"]), owner, "dX_partial")
        rows = fixture["sp_token_indices"][str(owner["rank"])] if mode == "tp_sp" else list(range(4))
        dc = row_sum([g[i] for i in rows])
        sink["c_partials"].append({"rank": owner["rank"], "global_rows": list(rows), "dc": dc,
                                   "meaning": "unique token contribution" if mode == "tp_sp" else "same logical gradient replica"})
        owner["complete"] = True
    dx = matrix_sum([owner["dX_partial"] for owner in sink["owners"]], sink, "dX_sum")
    gradients = {"X": dx, "A": zeros(2, 4), "a": [0.0] * 4, "B": zeros(4, 2)}
    sink["gradients"] = gradients
    for owner in sink["owners"]:
        for local, global_feature in enumerate(owner["feature_indices"]):
            for i in range(2):
                gradients["A"][i][global_feature] = owner["dA"][i][local]
            gradients["a"][global_feature] = owner["da"][local]
            gradients["B"][global_feature] = list(owner["dB"][local])
    if mode == "tp_sp":
        gradients["c"] = [sum(part["dc"][j] for part in sink["c_partials"]) for j in range(2)]
        sink["c_after_sync_replicas"] = [list(gradients["c"]) for _ in range(2)]
        for rank in range(2):
            rows = fixture["sp_token_indices"][str(rank)]
            sink["input_gradient_shards"].append({"rank": rank, "global_rows": list(rows),
                                                  "dX": [list(dx[i]) for i in rows]})
    else:
        gradients["c"] = list(sink["c_partials"][0]["dc"])
        sink["replicated_input_gradients"] = [[list(row) for row in dx] for _ in range(2)]
