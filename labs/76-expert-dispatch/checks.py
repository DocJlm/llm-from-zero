"""Validate saved shapes, identity/copy relations and scalar comparisons; never dispatch or matmul."""
import math

ORIGINAL = ((0, 1, 2, 3), (4, 5, 6, 7))
PACKED = ((0, 2, 1, 3), (4, 6, 5, 7))
RECEIVED = ((0, 2, 4, 6, 5), (1, 3, 7))
ORDERED = ((0, 4, 6, 2, 5), (1, 3, 7))
SOURCE_P = ((0, 2, 1, 3), (0, 2, 1, 3))
DEST_P = ((0, 2, 3, 1, 4), (0, 1, 2))
DEST_INVERSE = ((0, 3, 1, 2, 4), (0, 1, 2))
GROUPS = ("configuration_and_independent_P", "route_identity_permutations_and_inverse",
          "loads_splits_and_empty_expert", "forward_Y_and_loss", "backward_dX_and_dW",
          "work_and_logical_payload_accounting", "saved_source_and_result_identity")
ZERO_FIELDS = ("updates", "rng_calls", "router_or_topk_calls", "finite_differences",
               "special_function_calls", "actual_communication_calls", "benchmark_calls")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def shape(value, dimensions):
    if not dimensions:
        return finite(value)
    return isinstance(value, list) and len(value) == dimensions[0] and all(shape(v, dimensions[1:]) for v in value)


def all_finite(value):
    if isinstance(value, dict):
        return all(all_finite(v) for v in value.values())
    if isinstance(value, list):
        return all(all_finite(v) for v in value)
    return math.isfinite(value) if type(value) in (int, float) else True


def record(groups, name, function):
    group = {"name": name, "status": "running", "details": []}
    groups.append(group)
    def check(label, condition):
        group["details"].append({"label": label, "passed": bool(condition)})
        require(condition, label)
    try:
        function(check)
        group["status"] = "passed"
    except BaseException:
        group["status"] = "failed"
        raise


def configuration(config, groups):
    def run(check):
        f = config["fixed_routes_linear_experts"]
        check("one fixed fixture and dtype", config["fixture_count"] == 1 and f["dtype"] == "float64")
        check("fixed dimensions and axes", [f[k] for k in ("num_tokens", "hidden_in", "hidden_out", "num_experts", "owner_count", "topk")] == [4,2,2,4,2,2]
              and f["parameter_orientation"] == "W[expert][out][in]")
        check("finite input arrays", shape(f["X"], [4,2]) and shape(f["W"], [4,2,2]) and shape(f["upstream_G"], [4,2])
              and shape(f["route_weights"], [4,2]) and shape(f["independent_reference_P"], [4,4]))
        check("fixed ownership", f["token_owner"] == [0,0,1,1] and f["expert_owner"] == [0,0,1,1])
        check("loss has no averaging denominator", f["loss"] == "sum_tj upstream_G[t,j] * Y[t,j]")
        check("no extra routing or capacity variants", f["weights_fixed_no_router_grad"] is True and f["gradients_requested"] == ["X", "W"]
              and f["capacity_factor"] is None and all(f[k] is False for k in ("bias", "shared_expert", "padding", "residual")))
        for t in range(4):
            ids, weights, p = f["expert_ids"][t], f["route_weights"][t], f["independent_reference_P"][t]
            check(f"two distinct valid expert IDs t{t}", len(ids) == 2 and len(set(ids)) == 2 and all(type(e) is int and 0 <= e < 4 for e in ids))
            check(f"positive weights sum to one t{t}", all(w > 0 for w in weights) and sum(weights) == 1)
            for e in range(4):
                # Metadata equality only. The reference uses its own literal P, never this lookup.
                expected = weights[ids.index(e)] if e in ids else 0
                check(f"independent P agrees with route metadata t{t}/e{e}", p[e] == expected)
    record(groups, GROUPS[0], run)


def postprocess(report, groups, comparisons, current_sources, input_identity):
    config, c, r = report["config"], report["candidate"], report["reference"]
    f = config["fixed_routes_linear_experts"]

    def identity(row, check, label):
        rid = row["route_id"]
        check(label + " valid route ID", type(rid) is int and 0 <= rid < 8)
        t, slot = divmod(rid, 2)
        expert = f["expert_ids"][t][slot]
        check(label + " token/expert/owner/weight", all(row[key] == value for key, value in {
            "token":t, "slot":slot, "expert":expert, "source":f["token_owner"][t],
            "destination":f["expert_owner"][expert], "weight":f["route_weights"][t][slot], "x":f["X"][t]}.items()))

    def layout(check):
        check("eight original route records", len(c["routes"]) == 8 and [row["route_id"] for row in c["routes"]] == list(range(8)))
        for row in c["routes"]:
            identity(row, check, "original")
        check("two source and destination plans", len(c["layout"]["source"]) == len(c["layout"]["destination"]) == 2)
        for owner in range(2):
            source, destination = c["layout"]["source"][owner], c["layout"]["destination"][owner]
            check(f"source{owner} literal identity and permutation", source == {"owner":owner,
                "original_route_ids":list(ORIGINAL[owner]), "packed_route_ids":list(PACKED[owner]),
                "permutation":list(SOURCE_P[owner]), "inverse":list(SOURCE_P[owner]),
                "send_splits":[[2,2],[3,1]][owner]})
            check(f"destination{owner} literal identity and inverse", destination == {"owner":owner,
                "received_route_ids":list(RECEIVED[owner]), "expert_ordered_route_ids":list(ORDERED[owner]),
                "permutation":list(DEST_P[owner]), "inverse":list(DEST_INVERSE[owner]),
                "receive_splits":[[2,3],[2,1]][owner]})
            for plan in (source, destination):
                check(f"owner{owner} inverse positions", all(plan["inverse"][old] == new for new, old in enumerate(plan["permutation"])))
        expected_ids = {"source_original":ORIGINAL, "source_packed":PACKED, "destination_received":RECEIVED,
                        "expert_ordered":ORDERED, "expert_outputs":ORDERED, "destination_restored":RECEIVED,
                        "source_returned_packed":PACKED, "source_restored":ORIGINAL}
        for phase in ("forward", "backward"):
            data = c[phase]
            check(phase + " completed", data["complete"] is True)
            outputs = {row["route_id"]:row for owner_rows in data["expert_outputs"] for row in owner_rows}
            for stage, ids in expected_ids.items():
                check(phase + "/" + stage + " two owners", len(data[stage]) == 2)
                for owner in range(2):
                    rows = data[stage][owner]
                    check(f"{phase}/{stage}/{owner} full route order", [row["route_id"] for row in rows] == list(ids[owner]))
                    for row in rows:
                        identity(row, check, phase + "/" + stage)
                        if phase == "backward":
                            check("unweighted upstream G identity", row["g"] == f["upstream_G"][row["token"]])
                        if stage in ("expert_outputs", "destination_restored", "source_returned_packed", "source_restored"):
                            check("returned full row equals saved expert result", row == outputs[row["route_id"]])
            check(phase + " eight saved combine contributions", len(data["combine_contributions"]) == 8)
            field = "weighted_z" if phase == "forward" else "dx_route"
            for rid, contribution in enumerate(data["combine_contributions"]):
                row = outputs[rid]
                check(phase + " route-to-token contribution " + str(rid), contribution ==
                      {"source":row["source"], "route_id":rid, "token":row["token"], "contribution":row[field]})
            for row in outputs.values():
                if phase == "forward":
                    check("saved expert z and weighted_z shapes", shape(row["z"], [2]) and shape(row["weighted_z"], [2]))
                else:
                    check("cached gate once and saved analytic contribution shapes", row["cached_weight"] == row["weight"] and
                          shape(row["weighted_g"], [2]) and shape(row["dW_contribution"], [2,2]) and shape(row["dx_route"], [2]))
    record(groups, GROUPS[1], layout)

    def loads(check):
        expected = config["paper_expected_metadata_not_results"]
        check("fixed expert route IDs including empty expert", c["expert_route_ids"] == [[0,4,6],[2,5],[1,3,7],[]])
        check("expert and owner loads", [len(ids) for ids in c["expert_route_ids"]] == expected["expert_load"] and
              [len(rows) for rows in c["forward"]["expert_outputs"]] == expected["owner_load"])
        send = [p["send_splits"] for p in c["layout"]["source"]]
        receive = [p["receive_splits"] for p in c["layout"]["destination"]]
        check("send and receive splits are transposed", send == expected["source_destination_counts"] and
              receive == expected["destination_receive_splits"] and all(send[s][d] == receive[d][s] for s in range(2) for d in range(2)))
        local = sum(row["source"] == row["destination"] for row in c["routes"])
        check("three local and five remote routes", local == expected["local_routes"] == 3 and 8-local == expected["remote_routes"] == 5)
        check("empty expert gradient is a genuine dense reference tensor", r["backward"]["empty_expert_gradient_is_tensor"] is True and
              r["backward"]["empty_expert_gradient_shape"] == [2,2] and
              c["backward"]["dW"][3] == r["backward"]["dW"][3] == [[0.0,0.0],[0.0,0.0]])
        check("no empty owner or zero split is claimed tested", expected["empty_owners_tested"] == [] and all(len(rows)>0 for rows in c["forward"]["expert_outputs"]))
    record(groups, GROUPS[2], loads)

    def compare(check, name, a, b, dims, index=()):
        if dims:
            check(name + " finite shape " + str(index), shape(a,dims) and shape(b,dims))
            for i in range(dims[0]):
                compare(check,name,a[i],b[i],dims[1:],index+(i,))
            return
        check(name + " finite coordinate " + str(index), finite(a) and finite(b))
        error = abs(a-b)
        tolerance = config["comparison"]["atol"] + config["comparison"]["rtol"] * abs(b)
        pair = {"name":name,"index":list(index),"candidate":a,"reference":b,
                "absolute_error":error,"tolerance":tolerance,"passed":error<=tolerance}
        comparisons.append(pair)
        check(name + " scalar pair " + str(index), pair["passed"])

    def forward_values(check):
        check("full dense expert outputs retained including unused expert", shape(r["forward"]["all_expert_outputs"],[4,4,2]) and
              shape(r["forward"]["weighted_expert_outputs"],[4,4,2]))
        compare(check,"Y",c["forward"]["Y"],r["forward"]["Y"],[4,2])
        compare(check,"loss",c["forward"]["loss"],r["forward"]["loss"],[])
    record(groups, GROUPS[3], forward_values)

    def backward_values(check):
        compare(check,"dX",c["backward"]["dX"],r["backward"]["dX"],[4,2])
        compare(check,"dW",c["backward"]["dW"],r["backward"]["dW"],[4,2,2])
        check("33 complete coordinate pairs",len(comparisons)==33)
    record(groups, GROUPS[4], backward_values)

    def accounting(check):
        counts = report["calls"]
        check("four completed path phases only", counts["paths"] == {p:{phase:{"attempted":1,"completed":1} for phase in ("forward","backward")} for p in ("reference","candidate")})
        check("one autograd and one analytic backward", counts["autograd"] == counts["analytic_backward"] == {"attempted":1,"completed":1})
        check("all excluded computation counters zero", counts["zero_work"] == dict.fromkeys(ZERO_FIELDS,0))
        check("16 dense rows and eight dispatched rows",r["forward"]["token_expert_row_products"]==16 and
              c["row_work"] == {phase:{"attempted":8,"completed":8} for phase in ("forward","backward")})
        messages = c["transfers"]
        check("32 logical transfer records, not network calls",len(messages)==32)
        direction_fields = {"forward_to_expert":"x","forward_to_source":"weighted_z","backward_to_expert":"g","backward_to_source":"dx_route"}
        found=set(); payload={key:{"vector":0,"weight":0,"total":0,"remote_records":0} for key in direction_fields}
        forward_rows={row["route_id"]:row for rows in c["forward"]["expert_outputs"] for row in rows}
        backward_rows={row["route_id"]:row for rows in c["backward"]["expert_outputs"] for row in rows}
        for message in messages:
            direction,rid=message["direction"],message["route_id"]
            check("unique direction and role ID",direction in direction_fields and type(rid)is int and 0<=rid<8 and (direction,rid) not in found)
            found.add((direction,rid)); route=c["routes"][rid]
            sending_forward=direction.endswith("to_expert")
            sender=route["source"] if sending_forward else route["destination"]
            receiver=route["destination"] if sending_forward else route["source"]
            remote=sender!=receiver; field=direction_fields[direction]
            vector=route["x"] if field=="x" else f["upstream_G"][route["token"]] if field=="g" else (forward_rows if field=="weighted_z" else backward_rows)[rid][field]
            check("logical message identity and payload copy",message=={"direction":direction,"route_id":rid,"token":route["token"],
                  "expert":route["expert"],"source_owner":route["source"],"expert_owner":route["destination"],
                  "sender":sender,"receiver":receiver,"remote":remote,"vector_role":field,"vector":vector,
                  "fixed_weight_payload":route["weight"] if direction=="forward_to_expert" else None,
                  "vector_send_bytes":16 if remote else 0,"weight_send_bytes":8 if remote and direction=="forward_to_expert" else 0,
                  "total_send_bytes":(24 if direction=="forward_to_expert" else 16) if remote else 0})
            payload[direction]["vector"]+=message["vector_send_bytes"]
            payload[direction]["weight"]+=message["weight_send_bytes"]
            payload[direction]["total"]+=message["total_send_bytes"]
            payload[direction]["remote_records"]+=int(remote)
        check("all four directions contain all eight role IDs",found=={(d,rid) for d in direction_fields for rid in range(8)})
        check("logical remote sends 320 vector plus 40 gate bytes",payload=={
            d:{"vector":80,"weight":40 if d=="forward_to_expert" else 0,"total":120 if d=="forward_to_expert" else 80,"remote_records":5} for d in direction_fields})
        check("saved 360B accounting and scope",report["logical_payload"]=={"by_direction":payload,"vector_bytes":320,"fixed_weight_bytes":40,"total_remote_send_bytes":360,
              "actual_network_calls":0,"excluded":config["logical_remote_send_payload_not_network_measurement"]["excluded"]})
    record(groups, GROUPS[5], accounting)

    def identities(check):
        check("source and input identity",report["sources"]==current_sources and report["input_identity"]==input_identity)
        check("all reference inputs retained",r["forward"]["X"]==f["X"] and r["forward"]["W"]==f["W"] and
              r["forward"]["G"]==f["upstream_G"] and r["forward"]["P"]==f["independent_reference_P"])
        check("reference software and shape contract",r["software"]["torch"].split("+")[0]=="2.8.0" and
              r["software"]["device"]=="cpu" and r["software"]["dtype"]=="torch.float64" and
              report["metadata"]=={"X":[4,2],"W":[4,2,2],"G":[4,2],"P":[4,4],"Y":[4,2],"dX":[4,2],"dW":[4,2,2],
              "unique_parameter_scalars":16,"original_tokens":4,"routes":8,"token_owner":[0,0,1,1],"expert_owner":[0,0,1,1],
              "W_axes":"expert,out,in","loss_reduction":"sum, no mean denominator","router_gradient":False})
        check("all four outputs marked complete",all(part[phase]["complete"] is True for part in (r,c) for phase in ("forward","backward")))
        check("all saved numbers finite",all_finite(report))
    record(groups, GROUPS[6], identities)
