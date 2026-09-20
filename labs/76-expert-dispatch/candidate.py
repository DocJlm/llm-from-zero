"""Original two-layer owner dispatch, actual inverse return, and analytic backward."""


def copied(row):
    return {key: list(value) if isinstance(value, list) else value for key, value in row.items()}


def permutation(original, ordered):
    # new[i] = old[p[i]], old[j] = new[inverse[j]].
    positions = {row["route_id"]: i for i, row in enumerate(original)}
    p = [positions[row["route_id"]] for row in ordered]
    inverse = [None] * len(p)
    for new, old in enumerate(p):
        inverse[old] = new
    return p, inverse


def transfer(sink, direction, rows, sender, receiver, field, include_weight, delivered, persist):
    for row in rows:
        remote = sender != receiver
        item = {"direction": direction, "route_id": row["route_id"], "token": row["token"],
                "expert": row["expert"], "source_owner": row["source"], "expert_owner": row["destination"],
                "sender": sender, "receiver": receiver, "remote": remote, "vector_role": field,
                "vector": list(row[field]), "fixed_weight_payload": row["weight"] if include_weight else None,
                "vector_send_bytes": 16 if remote else 0,
                "weight_send_bytes": 8 if remote and include_weight else 0}
        item["total_send_bytes"] = item["vector_send_bytes"] + item["weight_send_bytes"]
        sink["transfers"].append(item)
        delivered.append(copied(row))
        persist()


def pack_to_experts(fixture, sink, source_original, phase, persist):
    layout = sink["layout"]
    data = sink[phase]
    field = "x" if phase == "forward" else "g"
    direction = "forward_to_expert" if phase == "forward" else "backward_to_expert"
    data["source_original"] = source_original
    data["source_packed"] = [[], []]
    for source in range(2):
        p = layout["source"][source]["permutation"]
        data["source_packed"][source] = [copied(source_original[source][i]) for i in p]
    persist()
    data["destination_received"] = [[], []]
    for destination in range(2):
        for source in range(2):
            # Slice the real packed buffer using its destination split, not a freshly sorted lookup.
            splits = layout["source"][source]["send_splits"]
            start = sum(splits[:destination])
            rows = data["source_packed"][source][start:start + splits[destination]]
            transfer(sink, direction, rows, source, destination, field, phase == "forward",
                     data["destination_received"][destination], persist)
            persist()
    data["expert_ordered"] = [[], []]
    for destination in range(2):
        received = data["destination_received"][destination]
        p = layout["destination"][destination]["permutation"]
        data["expert_ordered"][destination] = [copied(received[i]) for i in p]
    persist()


def return_to_sources(sink, phase, field, persist):
    layout, data = sink["layout"], sink[phase]
    direction = "forward_to_source" if phase == "forward" else "backward_to_source"
    data["destination_restored"] = [[], []]
    data["source_returned_packed"] = [[], []]
    for destination in range(2):
        inverse = layout["destination"][destination]["inverse"]
        ordered = data["expert_outputs"][destination]
        restored = [copied(ordered[i]) for i in inverse]
        data["destination_restored"][destination] = restored
        persist()
        for source in range(2):
            splits = layout["destination"][destination]["receive_splits"]
            start = sum(splits[:source])
            rows = restored[start:start + splits[source]]
            transfer(sink, direction, rows, destination, source, field, False,
                     data["source_returned_packed"][source], persist)
            persist()
    data["source_restored"] = [[], []]
    for source in range(2):
        inverse = layout["source"][source]["inverse"]
        packed = data["source_returned_packed"][source]
        data["source_restored"][source] = [copied(packed[i]) for i in inverse]
    persist()


def forward(fixture, sink, persist):
    sink.update({"routes": [], "layout": {"source": [], "destination": []}, "transfers": [],
                 "forward": {}, "backward": {}, "expert_route_ids": [[], [], [], []],
                 "row_work": {"forward": {"attempted": 0, "completed": 0},
                              "backward": {"attempted": 0, "completed": 0}}})
    for token in range(4):
        for slot in range(2):
            expert = fixture["expert_ids"][token][slot]
            row = {"route_id": 2 * token + slot, "token": token, "slot": slot,
                   "source": fixture["token_owner"][token], "expert": expert,
                   "destination": fixture["expert_owner"][expert],
                   "weight": float(fixture["route_weights"][token][slot]), "x": [float(v) for v in fixture["X"][token]]}
            sink["routes"].append(row)
            sink["expert_route_ids"][expert].append(row["route_id"])
            persist()
    original = [[copied(r) for r in sink["routes"] if r["source"] == source] for source in range(2)]
    for source, rows in enumerate(original):
        ordered = sorted(rows, key=lambda r: (r["destination"], r["expert"], r["token"], r["slot"]))
        p, inverse = permutation(rows, ordered)
        sink["layout"]["source"].append({"owner": source, "original_route_ids": [r["route_id"] for r in rows],
            "packed_route_ids": [r["route_id"] for r in ordered], "permutation": p, "inverse": inverse,
            "send_splits": [sum(r["destination"] == d for r in rows) for d in range(2)]})
    # Build only metadata here; pack_to_experts subsequently moves actual vector records through both layers.
    for destination in range(2):
        ids = [rid for source in sink["layout"]["source"] for rid in source["packed_route_ids"]
               if sink["routes"][rid]["destination"] == destination]
        received = [sink["routes"][rid] for rid in ids]
        ordered = sorted(received, key=lambda r: (r["expert"], r["source"], r["token"], r["slot"]))
        p, inverse = permutation(received, ordered)
        sink["layout"]["destination"].append({"owner": destination, "received_route_ids": ids,
            "expert_ordered_route_ids": [r["route_id"] for r in ordered], "permutation": p, "inverse": inverse,
            "receive_splits": [sum(r["source"] == s for r in received) for s in range(2)]})
    persist()
    pack_to_experts(fixture, sink, original, "forward", persist)
    data = sink["forward"]
    data["expert_outputs"] = [[], []]
    for owner in range(2):
        for row in data["expert_ordered"][owner]:
            sink["row_work"]["forward"]["attempted"] += 1
            persist()
            matrix = fixture["W"][row["expert"]]
            z = [sum(matrix[out][inside] * row["x"][inside] for inside in range(2)) for out in range(2)]
            output = copied(row)
            output["z"] = z
            output["weighted_z"] = [row["weight"] * value for value in z]
            data["expert_outputs"][owner].append(output)
            sink["row_work"]["forward"]["completed"] += 1
            persist()
    return_to_sources(sink, "forward", "weighted_z", persist)
    data["Y"] = [[0.0, 0.0] for _ in range(4)]
    data["combine_contributions"] = []
    for source, rows in enumerate(data["source_restored"]):
        for row in rows:
            for out in range(2):
                data["Y"][row["token"]][out] += row["weighted_z"][out]
            data["combine_contributions"].append({"source": source, "route_id": row["route_id"],
                "token": row["token"], "contribution": list(row["weighted_z"])})
            persist()
    data["loss"] = sum(fixture["upstream_G"][t][j] * data["Y"][t][j] for t in range(4) for j in range(2))
    data["complete"] = True
    persist()


def backward(fixture, sink, persist):
    original = [[], []]
    for route in sink["routes"]:
        row = copied(route)
        # Weight remains route identity metadata. This direction transmits only the unweighted g vector.
        row["g"] = [float(v) for v in fixture["upstream_G"][row["token"]]]
        original[row["source"]].append(row)
    pack_to_experts(fixture, sink, original, "backward", persist)
    cached = {row["route_id"]: row for rows in sink["forward"]["expert_outputs"] for row in rows}
    data = sink["backward"]
    data["dW"] = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(4)]
    data["expert_outputs"] = [[], []]
    for owner in range(2):
        for row in data["expert_ordered"][owner]:
            sink["row_work"]["backward"]["attempted"] += 1
            persist()
            saved = cached[row["route_id"]]
            if any(saved[key] != row[key] for key in ("token", "slot", "source", "expert", "destination", "weight", "x")):
                raise ValueError("Backward route identity differs from cached forward route")
            expert = saved["expert"]
            weighted_g = [saved["weight"] * value for value in row["g"]]
            dw = [[weighted_g[out] * saved["x"][inside] for inside in range(2)] for out in range(2)]
            dx = [sum(fixture["W"][expert][out][inside] * weighted_g[out] for out in range(2)) for inside in range(2)]
            for out in range(2):
                for inside in range(2):
                    data["dW"][expert][out][inside] += dw[out][inside]
            output = copied(row)
            output.update({"cached_weight": saved["weight"], "weighted_g": weighted_g, "dW_contribution": dw, "dx_route": dx})
            data["expert_outputs"][owner].append(output)
            sink["row_work"]["backward"]["completed"] += 1
            persist()
    return_to_sources(sink, "backward", "dx_route", persist)
    data["dX"] = [[0.0, 0.0] for _ in range(4)]
    data["combine_contributions"] = []
    for source, rows in enumerate(data["source_restored"]):
        for row in rows:
            for inside in range(2):
                data["dX"][row["token"]][inside] += row["dx_route"][inside]
            data["combine_contributions"].append({"source": source, "route_id": row["route_id"],
                "token": row["token"], "contribution": list(row["dx_route"])})
            persist()
    data["complete"] = True
    persist()
