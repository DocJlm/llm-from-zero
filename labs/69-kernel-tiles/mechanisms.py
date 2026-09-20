"""Three fixed CPU tile examples. Addresses below count elements, not bytes.

These Python loops teach ownership, masks and reductions. They are not a
Triton interpreter, GPU simulator, benchmark, or general-purpose operator API.
"""

import math


ATOL = RTOL = 1e-12


def new_record(group, size):
    """The driver owns this mutable record before any candidate work begins."""
    return {
        "group": group, "complete": False, "stage": "created",
        "calls": {
            "candidate": {"attempted": 0, "completed": 0},
            "reference": {"attempted": 0, "completed": 0},
        },
        "inputs": {}, "output": [None] * size, "writes_per_output": [0] * size,
        "reference": None, "programs": [], "reads": [], "stores": [],
        "checks": [],
    }


def read_element(record, name, values, address, **coordinates):
    # No physical read occurs before this bound check. Masked lanes do not call it.
    if not 0 <= address < len(values):
        raise ValueError(f"{name}: illegal read address {address}")
    value = values[address]
    record["reads"].append({"array": name, "address": address, "value": value, **coordinates})
    return value


def store_element(record, address, value, **coordinates):
    if not 0 <= address < len(record["output"]):
        raise ValueError(f"illegal output address {address}")
    if record["writes_per_output"][address] != 0:
        raise ValueError(f"duplicate output write {address}")
    record["output"][address] = value
    record["writes_per_output"][address] += 1
    record["stores"].append({"address": address, "value": value, **coordinates})


def check(record, name, condition):
    passed = bool(condition)
    record["checks"].append({"name": name, "passed": passed})
    if not passed:
        raise ValueError(f"{record['group']}: check failed: {name}")


def close(a, b):
    # math.isclose alone would accept two equal infinities.
    return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= ATOL + RTOL * abs(b)


def counted_exp(value, counters, path):
    if counters["attempted"] >= 30:
        raise RuntimeError("fixed budget of at most 30 math.exp calls exhausted")
    counters["attempted"] += 1
    counters["by_path"][path]["attempted"] += 1
    answer = math.exp(value)
    counters["completed"] += 1
    counters["by_path"][path]["completed"] += 1
    if not math.isfinite(answer):
        raise ValueError("nonfinite exponential")
    return answer


def vector_candidate(record):
    x = [i - 6 for i in range(13)]
    y = [2 * i + 1 for i in range(13)]
    record["inputs"] = {"x": x, "y": y}
    for program in range(2):
        lanes = []
        record["programs"].append({"program": program, "lanes": lanes})
        for lane in range(8):
            offset = program * 8 + lane
            valid = offset < 13
            lanes.append({"lane": lane, "offset": offset, "valid": valid})
            if valid:
                a = read_element(record, "x", x, offset, program=program, lane=lane)
                b = read_element(record, "y", y, offset, program=program, lane=lane)
                store_element(record, offset, a + b, program=program, lane=lane)


def vector_reference():
    # Analytic oracle: no candidate loads, program IDs or lane calculations.
    return [3 * i - 5 for i in range(13)]


def vector_checks(record):
    check(record, "13 exact analytic outputs", record["output"] == record["reference"])
    check(record, "each output written once", record["writes_per_output"] == [1] * 13)
    for name in ("x", "y"):
        check(record, f"{name} reads exactly the 13 legal addresses",
              [r["address"] for r in record["reads"] if r["array"] == name] == list(range(13)))
    check(record, "three tail lanes are masked",
          [l["offset"] for p in record["programs"] for l in p["lanes"] if not l["valid"]] == [13, 14, 15])


def softmax_candidate(record, exp_counters):
    rows = [[0, 0, 0, 0, 0], [1000, 1001, 1002, 1003, 1004],
            [-1000, -999, -998, -997, -996]]
    physical = [v for row in rows for v in row + [123456] * 3]
    record["inputs"] = {"dense_rows": rows, "physical": physical,
                        "row_stride": 8, "column_stride": 1, "output_row_stride": 5}
    for program in range(2):
        row_records = []
        record["programs"].append({"program": program, "rows": row_records})
        for row in range(program, 3, 2):
            info = {"row": row, "lanes": [], "exponentials": []}
            row_records.append(info)
            tile = []
            for col in range(8):
                valid = col < 5
                address = row * 8 + col
                value = read_element(record, "input", physical, address, program=program, row=row, col=col) if valid else -math.inf
                tile.append(value)
                # JSON never contains a nonstandard -Infinity numeric literal.
                info["lanes"].append({"col": col, "potential_address": address,
                                      "valid": valid, "reduction_value": value if valid else "-inf"})
            maximum = max(tile)
            info["maximum"] = maximum
            for col, value in enumerate(tile):
                term = counted_exp(value - maximum, exp_counters, "candidate") if col < 5 else 0.0
                info["exponentials"].append(term)
            denominator = math.fsum(info["exponentials"])
            info["denominator"] = denominator
            for col in range(5):
                store_element(record, row * 5 + col, info["exponentials"][col] / denominator,
                              program=program, row=row, col=col)


def softmax_reference(exp_counters):
    # Independently stated dense fixture; no physical stride, tiles or masks.
    dense = ((0, 0, 0, 0, 0), (1000, 1001, 1002, 1003, 1004),
             (-1000, -999, -998, -997, -996))
    answer = []
    for row in dense:
        center = max(row)
        weights = [counted_exp(value - center, exp_counters, "reference") for value in row]
        total = math.fsum(weights)
        answer.extend(weight / total for weight in weights)
    return answer


def softmax_checks(record):
    out = record["output"]
    check(record, "15 finite nonnegative outputs", all(v is not None and math.isfinite(v) and v >= 0 for v in out))
    check(record, "independent stable dense reference", all(close(a, b) for a, b in zip(out, record["reference"])))
    check(record, "each output written once", record["writes_per_output"] == [1] * 15)
    check(record, "first row is uniform", all(close(v, 1 / 5) for v in out[:5]))
    check(record, "shifted rows agree", all(close(a, b) for a, b in zip(out[5:10], out[10:15])))
    sums = [math.fsum(out[start:start + 5]) for start in (0, 5, 10)]
    record["row_sums"] = sums
    check(record, "three row sums are one", all(close(v, 1.0) for v in sums))
    check(record, "15 valid physical reads and no padding reads",
          sorted(r["address"] for r in record["reads"]) == [r * 8 + c for r in range(3) for c in range(5)])
    expected_reads = [(p, row, col, row * 8 + col, 0 if row == 0 else (1000 if row == 1 else -1000) + col)
                      for p, row in ((0, 0), (0, 2), (1, 1)) for col in range(5)]
    check(record, "logical row and column select their own physical value",
          [(r["program"], r["row"], r["col"], r["address"], r["value"]) for r in record["reads"]] == expected_reads)
    check(record, "logical row and column own their dense output address",
          [(r["program"], r["row"], r["col"], r["address"]) for r in record["stores"]]
          == [(p, row, col, row * 5 + col) for p, row in ((0, 0), (0, 2), (1, 1)) for col in range(5)])
    check(record, "persistent row ownership is [0,2] and [1]",
          [[r["row"] for r in p["rows"]] for p in record["programs"]] == [[0, 2], [1]])
    check(record, "nine masked lanes use negative infinity and zero exponential",
          all(r["lanes"][c]["reduction_value"] == "-inf" and r["exponentials"][c] == 0
              for p in record["programs"] for r in p["rows"] for c in range(5, 8)))


def matrix_candidate(record):
    m, n, k_size = 5, 7, 3
    bm, bn, bk, group_m = 2, 4, 2, 2
    a = [(i + 1) * (k + 1) for i in range(m) for k in range(k_size)]
    b = [(k + 1) * (j - 3) for k in range(k_size) for j in range(n)]
    record["inputs"] = {"A": a, "B": b, "A_shape": [m, k_size], "B_shape": [k_size, n]}
    grid_m = (m + bm - 1) // bm
    grid_n = (n + bn - 1) // bn
    for program in range(grid_m * grid_n):
        group = program // (group_m * grid_n)
        first_m = group * group_m
        actual_group_m = min(grid_m - first_m, group_m)
        within_group = program % (group_m * grid_n)
        tile_m = first_m + within_group % actual_group_m
        tile_n = within_group // actual_group_m
        info = {"program": program, "group": group, "actual_group_m": actual_group_m,
                "tile_m": tile_m, "tile_n": tile_n, "k_tiles": [], "output_lanes": []}
        record["programs"].append(info)
        accumulator = [[0] * bn for _ in range(bm)]
        for k_start in range(0, k_size, bk):
            tile_info = {"k_start": k_start, "A_lanes": [], "B_lanes": []}
            info["k_tiles"].append(tile_info)
            a_tile = [[0] * bk for _ in range(bm)]
            b_tile = [[0] * bn for _ in range(bk)]
            for i in range(bm):
                raw_row = tile_m * bm + i
                row = raw_row % m
                for kk in range(bk):
                    k = k_start + kk
                    valid = k < k_size
                    value = read_element(record, "A", a, row * k_size + k, program=program, lane_i=i, raw_row=raw_row, row=row, k=k) if valid else 0
                    a_tile[i][kk] = value
                    tile_info["A_lanes"].append({"raw_row": raw_row, "wrapped_row": row, "k": k, "valid_k": valid, "value": value})
            for kk in range(bk):
                k = k_start + kk
                for j in range(bn):
                    raw_col = tile_n * bn + j
                    col = raw_col % n
                    valid = k < k_size
                    value = read_element(record, "B", b, k * n + col, program=program, k=k, lane_j=j, raw_col=raw_col, col=col) if valid else 0
                    b_tile[kk][j] = value
                    tile_info["B_lanes"].append({"k": k, "raw_col": raw_col, "wrapped_col": col, "valid_k": valid, "value": value})
            for i in range(bm):
                for j in range(bn):
                    for kk in range(bk):
                        accumulator[i][j] += a_tile[i][kk] * b_tile[kk][j]
        for i in range(bm):
            for j in range(bn):
                row, col = tile_m * bm + i, tile_n * bn + j
                valid = row < m and col < n
                info["output_lanes"].append({"row": row, "col": col, "valid": valid})
                if valid:
                    store_element(record, row * n + col, accumulator[i][j], program=program, row=row, col=col)


def matrix_reference():
    # 1**2 + 2**2 + 3**2 = 14; no candidate indexing, loading or reduction.
    return [14 * (row + 1) * (col - 3) for row in range(5) for col in range(7)]


def matrix_checks(record):
    check(record, "35 exact analytic outputs", record["output"] == record["reference"])
    check(record, "each output written once", record["writes_per_output"] == [1] * 35)
    check(record, "grouped program mapping including the final partial group",
          [[p["tile_m"], p["tile_n"]] for p in record["programs"]] == [[0, 0], [1, 0], [0, 1], [1, 1], [2, 0], [2, 1]])
    check(record, "last group has one M tile", [p["actual_group_m"] for p in record["programs"]] == [2, 2, 2, 2, 1, 1])
    check(record, "two K tiles per program", all([t["k_start"] for t in p["k_tiles"]] == [0, 2] for p in record["programs"]))
    check(record, "K padding is zero with no K=3 reads",
          all(lane["value"] == 0 for p in record["programs"] for t in p["k_tiles"] for name in ("A_lanes", "B_lanes") for lane in t[name] if not lane["valid_k"])
          and all(0 <= r["k"] < 3 for r in record["reads"]))
    check(record, "all 108 actual A/B reads have legal coordinates and addresses",
          len(record["reads"]) == 108 and all(
              (r["array"] == "A" and 0 <= r["row"] < 5 and r["address"] == r["row"] * 3 + r["k"] and 0 <= r["address"] < 15)
              or (r["array"] == "B" and 0 <= r["col"] < 7 and r["address"] == r["k"] * 7 + r["col"] and 0 <= r["address"] < 21)
              for r in record["reads"]))
    # This fixed expected ownership list is independent of candidate group mapping.
    mapping = ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1))
    expected_a = [(p, i, tm * 2 + i, (tm * 2 + i) % 5, k, ((tm * 2 + i) % 5) * 3 + k)
                  for p, (tm, _) in enumerate(mapping) for i in range(2) for k in range(3)]
    actual_a = [(r["program"], r["lane_i"], r["raw_row"], r["row"], r["k"], r["address"])
                for r in record["reads"] if r["array"] == "A"]
    check(record, "A reads follow each program's logical row and K coordinates", sorted(actual_a) == sorted(expected_a))
    expected_b = [(p, k, j, tn * 4 + j, (tn * 4 + j) % 7, k * 7 + (tn * 4 + j) % 7)
                  for p, (_, tn) in enumerate(mapping) for k in range(3) for j in range(4)]
    actual_b = [(r["program"], r["k"], r["lane_j"], r["raw_col"], r["col"], r["address"])
                for r in record["reads"] if r["array"] == "B"]
    check(record, "B reads follow each program's K and logical column coordinates", sorted(actual_b) == sorted(expected_b))
    expected_stores = [(p, tm * 2 + i, tn * 4 + j, (tm * 2 + i) * 7 + tn * 4 + j)
                       for p, (tm, tn) in enumerate(mapping) for i in range(2) for j in range(4)
                       if tm * 2 + i < 5 and tn * 4 + j < 7]
    check(record, "each output belongs to its unwrapped program tile",
          [(r["program"], r["row"], r["col"], r["address"]) for r in record["stores"]] == expected_stores)
    check(record, "wrapped loads do not authorize out-of-bounds stores",
          len(record["stores"]) == 35 and all(r["address"] == r["row"] * 7 + r["col"] and 0 <= r["row"] < 5 and 0 <= r["col"] < 7 for r in record["stores"]))
