"""One-process message diagrams, not a real collective backend.

Every cell carries its original rank and coordinate. Immutable cells and
round-start snapshots make the ring independent of Python loop order.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Cell:
    value: int
    origins: tuple

    def saved(self):
        return {"value": self.value, "origins": [list(x) for x in self.origins]}


def cells(rows):
    return tuple(tuple(Cell(v, ((r, c),)) for c, v in enumerate(row))
                 for r, row in enumerate(rows))


def combine(left, right):
    origins = left.origins + right.origins
    if len(origins) != len(set(origins)):
        raise ValueError("duplicate contribution")
    if len({coordinate for _, coordinate in origins}) != 1:
        raise ValueError("different coordinates cannot be reduced")
    return Cell(left.value + right.value, tuple(sorted(origins)))


def saved_rows(rows):
    return [[x.saved() for x in row] for row in rows]


class Messages:
    def __init__(self, phase, sink):
        self.phase, self.sink = phase, sink

    def send(self, src, dst, values, *, round_index=0, chunk=None):
        payload = tuple(values)
        self.sink.append({
            "phase": self.phase, "round": round_index, "src": src, "dst": dst,
            "chunk": chunk, "values": [x.value for x in payload],
            "contributors": [[list(o) for o in x.origins] for x in payload],
            "element_count": len(payload), "payload_bytes": 8 * len(payload),
            "remote": src != dst,
        })
        return payload


def broadcast(config, messages):
    rows, root = cells(config["inputs"]), config["root_global_rank"]
    output = []
    for rank in config["world_ranks"]:
        output.append(messages.send(root, rank, rows[root]))
    return {"root": root, "outputs": saved_rows(output)}


def reduce_to_root(config, messages):
    rows, root = cells(config["inputs"]), config["root_global_rank"]
    result = rows[root]
    for rank in config["world_ranks"]:
        if rank == root:
            continue
        incoming = messages.send(rank, root, rows[rank])
        result = tuple(combine(a, b) for a, b in zip(result, incoming))
    outputs = [None] * len(rows)
    outputs[root] = [c.saved() for c in result]
    return {"root": root, "outputs": outputs,
            "non_root_meaning": "undefined; null is a report marker"}


def ring(config, messages, snapshots):
    state = cells(config["inputs"])
    size = len(state)
    snapshots.append({"phase": "initial", "round": -1, "ranks": saved_rows(state)})
    for j in range(size - 1):
        old = state
        # All sends use the same immutable beginning-of-round state.
        incoming = {}
        for rank in range(size):
            chunk = (rank - j - 1) % size
            dst = (rank + 1) % size
            payload = messages.send(rank, dst, [old[rank][chunk]], round_index=j, chunk=chunk)
            incoming[dst] = (chunk, payload[0])
        new = [list(row) for row in old]
        for rank, (chunk, value) in incoming.items():
            expected = (rank - j - 2) % size
            if chunk != expected:
                raise ValueError("ring reduction chunk mismatch")
            new[rank][chunk] = combine(old[rank][chunk], value)
            if len(new[rank][chunk].origins) != j + 2:
                raise ValueError("ring reduction contributor count")
        state = tuple(tuple(row) for row in new)
        snapshots.append({"phase": "reduce_scatter", "round": j, "ranks": saved_rows(state)})
    shards = tuple((state[r][r],) for r in range(size))
    for j in range(size - 1):
        old = state
        incoming = {}
        for rank in range(size):
            chunk = (rank - j) % size
            if old[rank][chunk].origins != tuple((r, chunk) for r in range(size)):
                raise ValueError("all-gather must send a fully reduced chunk")
            dst = (rank + 1) % size
            payload = messages.send(rank, dst, [old[rank][chunk]],
                                    round_index=j + size - 1, chunk=chunk)
            incoming[dst] = (chunk, payload[0])
        new = [list(row) for row in old]
        for rank, (chunk, value) in incoming.items():
            if chunk != (rank - j - 1) % size:
                raise ValueError("ring gather chunk mismatch")
            new[rank][chunk] = value  # Copy. Never add an old partial sum here.
        state = tuple(tuple(row) for row in new)
        snapshots.append({"phase": "all_gather", "round": j, "ranks": saved_rows(state)})
    return {"reduce_scatter": saved_rows(shards), "all_reduce": saved_rows(state)}


def all_gather_originals(config, messages):
    rows = cells(config["inputs"])
    output = [[] for _ in rows]
    for source, row in enumerate(rows):
        for destination in range(len(rows)):
            output[destination].extend(messages.send(source, destination, row))
    return {"outputs": saved_rows(output)}


def all_to_all_equal(config, messages):
    rows = cells(config["inputs"])
    output = [[] for _ in rows]
    for source, row in enumerate(rows):
        for destination, cell in enumerate(row):
            output[destination].extend(messages.send(source, destination, [cell], chunk=destination))
    return {"outputs": saved_rows(output)}


def check_splits(send, receive):
    size = len(send)
    if len(receive) != size or any(len(row) != size for row in send + receive):
        raise ValueError("split matrix shape")
    for source in range(size):
        for destination in range(size):
            count = send[source][destination]
            if type(count) is not int or count < 0 or count != receive[destination][source]:
                raise ValueError("split pair mismatch")


def all_to_all_variable(config, messages):
    cfg = config["variable_all_to_all"]
    send, receive = cfg["send_rows"], cfg["recv_rows"]
    check_splits(send, receive)
    rows, pairs = cells(cfg["inputs"]), []
    output = [[] for _ in rows]
    for source, row in enumerate(rows):
        offset = 0
        if sum(send[source]) != len(row):
            raise ValueError("split sum and input rows differ")
        for destination, count in enumerate(send[source]):
            pairs.append({"src": source, "dst": destination, "send_rows": count,
                          "receive_rows": receive[destination][source]})
            if count:
                payload = row[offset:offset + count]
                output[destination].extend(messages.send(source, destination, payload,
                                                         chunk=[offset, offset + count]))
            offset += count
    return {"pairs": pairs, "outputs": saved_rows(output)}


def subgroup_sum(config, messages):
    members = config["subgroup_global_members"]
    first, second = members
    rows = cells(config["inputs"])
    incoming = messages.send(second, first, rows[second])
    reduced = tuple(combine(a, b) for a, b in zip(rows[first], incoming))
    copied = messages.send(first, second, reduced)
    return {"global_members": members[:],
            "local_to_global": [{"local": i, "global": r} for i, r in enumerate(members)],
            "outputs": {str(first): [c.saved() for c in reduced],
                        str(second): [c.saved() for c in copied]},
            "divisor": len(members)}


def check_metadata(rows):
    if [r["rank"] for r in rows] != [0, 1, 2, 3]:
        raise ValueError("group membership")
    for name in ("op", "shape", "dtype", "semantic_label"):
        if any(row[name] != rows[0][name] for row in rows[1:]):
            raise ValueError("metadata mismatch: " + name)


def metadata_rejections(scenarios):
    """Four descriptions only. No messages or mismatched backend calls."""
    base = [{"rank": r, "op": "all_reduce", "shape": [4], "dtype": "int64",
             "semantic_label": "grad_A"} for r in range(4)]
    for case, rank, field, value in (
            ("shape_mismatch", 3, "shape", [3]),
            ("operation_mismatch", 1, "op", "broadcast"),
            ("semantic_mismatch", 1, "semantic_label", "grad_B")):
        modified = [dict(row) for row in base]
        modified[rank][field] = value
        try:
            check_metadata(modified)
        except ValueError as error:
            scenarios.append({"name": case, "rejected": True, "reason": str(error),
                              "new_messages": 0})
        else:
            raise ValueError("bad metadata was accepted")
    return scenarios
