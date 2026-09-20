"""Independent canonical full-state algorithm. No candidate packing/update helpers."""
import math


def full_reference(fixture, sink, costs):
    sink.update({"complete": False, "gradient_rows": [], "update_rows": [],
                 "g": [], "p": [], "m": [], "v": []})
    # Direct canonical paths: indices 0..5 are E, 6..9 W, 10..12 b.
    for j in range(13):
        row = {"coordinate": j, "rank_values": [], "complete": False}
        sink["gradient_rows"].append(row)
        for contribution in fixture["prescribed_gradient_contributions"]:
            if j < 6:
                first, second = contribution["E_input"], contribution["E_output"]
                value = first["numerators"][j] / first["denominator"]
                value += second["numerators"][j] / second["denominator"]
            else:
                name, offset = ("W", 6) if j < 10 else ("b", 10)
                part = contribution[name]
                value = part["numerators"][j - offset] / part["denominator"]
            row["rank_values"].append(value)
        row["mean"] = (row["rank_values"][0] + row["rank_values"][1]) / 2.0
        sink["g"].append(row["mean"])
        row["complete"] = True

    beta1 = fixture["update"]["beta1"][0] / fixture["update"]["beta1"][1]
    beta2 = fixture["update"]["beta2"][0] / fixture["update"]["beta2"][1]
    rate = fixture["update"]["learning_rate"][0] / fixture["update"]["learning_rate"][1]
    epsilon = fixture["update"]["epsilon"][0] / fixture["update"]["epsilon"][1]
    for j in range(13):
        row = {"coordinate": j, "complete": False}
        sink["update_rows"].append(row)
        costs["reference_coordinate_update"]["attempted"] += 1
        old = {name: fixture["initial_state"][name]["numerators"][j] /
               fixture["initial_state"][name]["denominator"] for name in ("p", "m", "v")}
        row["old"] = old
        gradient = sink["g"][j]
        row["m"] = beta1 * old["m"] + (1.0 - beta1) * gradient
        row["v"] = beta2 * old["v"] + (1.0 - beta2) * gradient * gradient
        row["m_hat"] = row["m"] / (1.0 - beta1 ** fixture["update"]["new_step"])
        row["v_hat"] = row["v"] / (1.0 - beta2 ** fixture["update"]["new_step"])
        costs["sqrt"]["attempted"] += 1
        denominator_root = math.sqrt(row["v_hat"])
        costs["sqrt"]["completed"] += 1
        row["sqrt"] = denominator_root
        row["p"] = old["p"] - rate * row["m_hat"] / (denominator_root + epsilon)
        for name in ("p", "m", "v"):
            sink[name].append(row[name])
        costs["reference_coordinate_update"]["completed"] += 1
        row["complete"] = True
    sink["step"] = fixture["update"]["new_step"]
    sink["complete"] = True
