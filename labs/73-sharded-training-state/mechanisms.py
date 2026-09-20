"""Two logical owners; ordinary Python, not a model or communication backend."""
import math


GROUPS = {"root": ("E", "b"), "child": ("W",)}


def make_shards(fixture, sink, checkpoint=None):
    sink.update({"step": fixture["initial_state"]["completed_step"], "ranks": [],
                 "update_rows": [], "rank_gradients": []})
    for rank in range(2):
        owner = {"rank": rank, "parameters": {}, "aliases": {}, "gradient_buffers": {}}
        sink["ranks"].append(owner)
        for spec in fixture["canonical_parameters"]:
            name, shape = spec["name"], spec["shape"]
            row_width = math.prod(shape[1:])
            local_rows = (shape[0] + 1) // 2
            parameter = {"name": name, "ids": [], "p": [], "m": [], "v": []}
            owner["parameters"][name] = parameter
            saved = None if checkpoint is None else checkpoint["ranks"][rank]["parameters"][name]
            for local in range(local_rows * row_width):
                logical = rank * local_rows * row_width + local
                coordinate = (spec["canonical_indices"][logical]
                              if logical < len(spec["canonical_indices"]) else None)
                parameter["ids"].append(coordinate)
                if coordinate is None:
                    parameter["p"].append(0.0)
                    continue
                for state_name in ("p", "m", "v"):
                    if saved is None:
                        initial = fixture["initial_state"][state_name]
                        value = initial["numerators"][coordinate] / initial["denominator"]
                    else:
                        value = saved[state_name][local]
                    parameter[state_name].append(value)
            for alias in spec["aliases"]:
                owner["aliases"][alias] = parameter  # Real same object, not equal copies.
    if checkpoint is not None:
        sink["step"] = checkpoint["step"]
    return sink


class PayloadLedger:
    """Declared slot lifetimes, NOT Python allocation tracking or device memory."""
    def __init__(self, sink):
        self.sink = sink
        sink.update({"events": [], "snapshots": [], "meaning": "declared_payload_only"})
        self.active = {}
        self.serial = 0

    def allocate(self, rank, label, slots, aliases=()):
        self.serial += 1
        storage_id = f"r{rank}:storage{self.serial}"
        item = {"storage_id": storage_id, "rank": rank, "label": label,
                "slots": slots, "aliases": list(aliases)}
        self.active[storage_id] = item
        self.sink["events"].append({"action": "allocate", **item})
        return storage_id

    def release(self, storage_id):
        item = self.active.pop(storage_id)
        self.sink["events"].append({"action": "release", **item})

    def snapshot(self, phase):
        # Unique IDs, not aliases and not historical addresses.
        live = [dict(item) for item in self.active.values()]
        row = {"phase": phase, "after_events": len(self.sink["events"]), "live": live,
               "bytes_per_rank": [8 * sum(x["slots"] for x in live if x["rank"] == r)
                                  for r in range(2)]}
        self.sink["snapshots"].append(row)


def group_slots(state, group, rows):
    """Candidate packed order: owner-major, then each parameter's local slots."""
    for owner in state["ranks"]:
        for name in GROUPS[group]:
            for local, coordinate in enumerate(owner["parameters"][name]["ids"]):
                rows.append({"parameter_owner": owner["rank"], "parameter": name,
                             "local_slot": local, "coordinate": coordinate})


def gather(state, group, phase, operations, ledger, costs):
    row = {"kind": "all_gather", "group": group, "phase": phase,
           "complete": False, "layout": [], "outputs": []}
    operations.append(row)
    costs["all_gather"]["attempted"] += 1
    group_slots(state, group, row["layout"])
    for rank in range(2):
        output = {"rank": rank, "values": [], "complete": False}
        row["outputs"].append(output)
        output["storage_id"] = ledger.allocate(rank, group + "_ag_" + phase,
                                               len(row["layout"]),
                                               ("embedding", "head") if group == "root" else ())
        for address in row["layout"]:
            parameter = state["ranks"][address["parameter_owner"]]["parameters"][address["parameter"]]
            output["values"].append(parameter["p"][address["local_slot"]])
        output["complete"] = True
    costs["all_gather"]["completed"] += 1
    row["complete"] = True
    ledger.snapshot(group + "_ag_" + phase)
    return row


def release_gather(row, ledger, phase):
    for output in row["outputs"]:
        ledger.release(output["storage_id"])
    ledger.snapshot(phase)


def prescribed_gradients(fixture, state):
    for contribution in fixture["prescribed_gradient_contributions"]:
        row = {"rank": contribution["rank"], "values": {}, "paths": {}, "complete": False}
        state["rank_gradients"].append(row)
        for name in ("E_input", "E_output", "W", "b"):
            part = contribution[name]
            row["paths"][name] = []
            for value in part["numerators"]:
                row["paths"][name].append(value / part["denominator"])
        for index, value in enumerate(row["paths"]["E_input"]):
            row["values"][index] = value + row["paths"]["E_output"][index]
        for index, value in enumerate(row["paths"]["W"], 6):
            row["values"][index] = value
        for index, value in enumerate(row["paths"]["b"], 10):
            row["values"][index] = value
        row["complete"] = True


def mean_reduce_scatter(state, group, operations, ledger, costs):
    row = {"kind": "mean_reduce_scatter", "group": group, "complete": False,
           "layout": [], "inputs": [], "outputs": []}
    operations.append(row)
    costs["mean_reduce_scatter"]["attempted"] += 1
    group_slots(state, group, row["layout"])
    for rank in range(2):
        entry = {"rank": rank, "values": [], "complete": False}
        row["inputs"].append(entry)
        entry["storage_id"] = ledger.allocate(rank, group + "_rs_input", len(row["layout"]))
        for address in row["layout"]:
            j = address["coordinate"]
            entry["values"].append(0.0 if j is None else state["rank_gradients"][rank]["values"][j])
        entry["complete"] = True
    shard_size = len(row["layout"]) // 2
    for rank in range(2):
        entry = {"rank": rank, "values": [], "coordinates": [], "complete": False}
        row["outputs"].append(entry)
        state["ranks"][rank]["gradient_buffers"][group] = entry
        entry["storage_id"] = ledger.allocate(rank, group + "_gradient", shard_size)
        for offset in range(rank * shard_size, (rank + 1) * shard_size):
            entry["coordinates"].append(row["layout"][offset]["coordinate"])
            entry["values"].append((row["inputs"][0]["values"][offset] +
                                     row["inputs"][1]["values"][offset]) / 2.0)
        entry["complete"] = True
    ledger.snapshot(group + "_rs_input_and_output")
    for entry in row["inputs"]:
        ledger.release(entry["storage_id"])
    ledger.snapshot(group + "_gradient_retained")
    costs["mean_reduce_scatter"]["completed"] += 1
    row["complete"] = True


def owner_update(fixture, state, costs):
    # Separate update implementation from reference.py; consumes only RS outputs.
    settings = fixture["update"]
    beta1 = settings["beta1"][0] / settings["beta1"][1]
    beta2 = settings["beta2"][0] / settings["beta2"][1]
    lr = settings["learning_rate"][0] / settings["learning_rate"][1]
    eps = settings["epsilon"][0] / settings["epsilon"][1]
    for owner in state["ranks"]:
        for group, names in GROUPS.items():
            buffer = owner["gradient_buffers"][group]
            base = 0
            for name in names:
                parameter = owner["parameters"][name]
                for local, j in enumerate(parameter["ids"]):
                    if j is None:
                        continue
                    row = {"rank": owner["rank"], "coordinate": j, "parameter": name,
                           "local_slot": local, "gradient_slot": base + local, "complete": False}
                    state["update_rows"].append(row)
                    costs["candidate_coordinate_update"]["attempted"] += 1
                    row["gradient"] = buffer["values"][base + local]
                    row["old"] = {key: parameter[key][local] for key in ("p", "m", "v")}
                    row["m"] = row["old"]["m"] * beta1 + row["gradient"] * (1.0 - beta1)
                    row["v"] = row["old"]["v"] * beta2 + row["gradient"] * row["gradient"] * (1.0 - beta2)
                    row["corrected_m"] = row["m"] / (1.0 - beta1 ** settings["new_step"])
                    row["corrected_v"] = row["v"] / (1.0 - beta2 ** settings["new_step"])
                    costs["sqrt"]["attempted"] += 1
                    root = math.sqrt(row["corrected_v"])
                    costs["sqrt"]["completed"] += 1
                    row["sqrt"] = root
                    row["p"] = row["old"]["p"] - lr * row["corrected_m"] / (root + eps)
                    for key in ("p", "m", "v"):
                        parameter[key][local] = row[key]
                    costs["candidate_coordinate_update"]["completed"] += 1
                    row["complete"] = True
                base += len(parameter["ids"])
    state["step"] = settings["new_step"]


def release_gradients(state, ledger):
    for owner in state["ranks"]:
        for buffer in owner["gradient_buffers"].values():
            ledger.release(buffer["storage_id"])
        owner["gradient_buffers"].clear()
    ledger.snapshot("step_complete_gradients_released")


def export_checkpoint(fixture, state, sources):
    result = {"schema": "lab73-checkpoint-v1", "world_size": 2, "step": state["step"],
              "update": fixture["update"], "parameter_specs": fixture["canonical_parameters"],
              "sources": sources, "ranks": []}
    for owner in state["ranks"]:
        saved = {"rank": owner["rank"], "parameters": {}}
        result["ranks"].append(saved)
        for name, parameter in owner["parameters"].items():
            valid = [i for i, j in enumerate(parameter["ids"]) if j is not None]
            saved["parameters"][name] = {
                "indices": [parameter["ids"][i] for i in valid],
                **{key: [parameter[key][i] for i in valid] for key in ("p", "m", "v")},
            }
    return result
