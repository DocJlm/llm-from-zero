"""Execute the fixed message simulation once, or inspect saved JSON only."""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import traceback


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_SHA = "2f3f4677bfdedd50e00c3f1b8a2f305a310d257ea81a7a8cd2ef56feec52365b"
DESIGNS = {
    "design.md": "1509fc99f2ef93e4dd7e35bd04b027f090b2480f92c6eb7619087a2341b4ba52",
    "design.json": "d09a62033afbe13fdc796227e3634f93f718301d04ba857ebae846af233ac837",
    "execution-design.md": "d60d1b107e172c546777b0d8069bf07886e8967c158c2fca83d8055cc5caef64",
}
PHASES = ("broadcast", "reduce", "ring", "all_gather", "all_to_all",
          "variable_all_to_all", "subgroup")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity(path, label):
    return {"path": label, "bytes": path.stat().st_size, "sha256": sha(path)}


def read_json(path):
    def bad(value):
        raise ValueError("non-standard JSON number " + value)
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=bad)


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
                         + "\n", encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def config_and_sources():
    require(sha(HERE / "config.json") == CONFIG_SHA, "fixed config changed")
    config = read_json(HERE / "config.json")
    sources = [identity(HERE / n, "labs/71-distributed-collectives/" + n)
               for n in ("mechanisms.py", "run_lab.py", "config.json")]
    designs = []
    for suffix, expected in DESIGNS.items():
        label = "research/reading/training-systems-collectives-" + suffix
        item = identity(ROOT / label, label)
        require(item["sha256"] == expected, "fixed design changed: " + suffix)
        designs.append(item)
    return config, {"schema": "collectives-sources-v1", "sources": sources, "designs": designs}


def values(row):
    return [c["value"] for c in row]


def origins(row):
    return [c["origins"] for c in row]


def fraction_pair(value):
    return [value.numerator, value.denominator]


def check_saved(config, report, checks=None):
    """Only saved arrays and integer/Fraction relations; never creates a message."""
    require(report["schema"] == "collectives-report-v1", "report schema")
    require(report["planned"] == config["budget"], "planned budget")
    require(list(report["phases"]) == list(PHASES), "phase identities")
    require(report["actual"] == {"simulations_attempted": 1, "simulations_completed": 1,
                                 "real_collectives": 0, "training_updates": 0,
                                 "random_draws": 0, "timing_samples": 0}, "actual scope")
    calls = report["calls"]
    require([x["name"] for x in calls] == list(PHASES) + ["metadata_prechecks"],
            "stage order")
    require(all(x["attempted"] == 1 and x["completed"] == 1 for x in calls), "stage status")
    p, rows = report["phases"], config["inputs"]
    size, root = len(rows), config["root_global_rank"]
    total = [sum(row[c] for row in rows) for c in range(4)]  # Definition, not ring routing.
    require(total == config["expected_by_hand"]["sum"], "hand sum")
    complete = [[[rank, c] for rank in range(size)] for c in range(4)]
    checks = [] if checks is None else checks

    def passed(name):
        checks.append({"name": name, "passed": True})

    for row in p["broadcast"]["outputs"]:
        require(values(row) == rows[root] and origins(row) == [[[root, c]] for c in range(4)],
                "broadcast values/origins")
    require(p["broadcast"]["root"] == root, "broadcast root")
    passed("broadcast")

    reduced = p["reduce"]["outputs"]
    require(p["reduce"]["root"] == root and len(reduced) == 4, "reduce root/length")
    require(values(reduced[root]) == total and origins(reduced[root]) == complete, "root sum")
    require(all(reduced[r] is None for r in range(4) if r != root), "non-root undefined")
    passed("reduce_root_only")

    for row in p["ring"]["all_reduce"]:
        require(values(row) == total and origins(row) == complete, "all-reduce result")
    require(len(p["ring"]["all_reduce"]) == 4, "all-reduce ranks")
    passed("all_reduce")

    original_flat = [v for row in rows for v in row]
    original_origins = [[[r, c]] for r in range(4) for c in range(4)]
    gathered = p["all_gather"]["outputs"]
    require(len(gathered) == 4, "gather ranks")
    for row in gathered:
        require(values(row) == original_flat and origins(row) == original_origins,
                "all-gather sender order")
    passed("all_gather_originals")

    shards = p["ring"]["reduce_scatter"]
    require(len(shards) == 4, "shard count")
    for rank, row in enumerate(shards):
        require(values(row) == [total[rank]] and origins(row) == [complete[rank]], "shard owner")
    passed("reduce_scatter_ownership")

    exchanged = p["all_to_all"]["outputs"]
    require(len(exchanged) == 4, "all-to-all ranks")
    for destination, row in enumerate(exchanged):
        require(values(row) == [rows[source][destination] for source in range(4)],
                "all-to-all values")
        require(origins(row) == [[[source, destination]] for source in range(4)],
                "all-to-all source order")
    passed("all_to_all_equal")

    messages, snapshots = report["messages"], report["ring_snapshots"]
    ring_messages = [m for m in messages if m["phase"] == "ring"]
    require(len(snapshots) == 7, "ring snapshot count")
    require(snapshots[0]["phase"] == "initial", "ring initial snapshot")
    for rank, row in enumerate(snapshots[0]["ranks"]):
        require(values(row) == rows[rank] and origins(row) == [[[rank, c]] for c in range(4)],
                "initial ring rows")
    for m in ring_messages:
        step, source, destination, chunk = m["round"], m["src"], m["dst"], m["chunk"]
        require(step in range(6) and source in range(4) and destination == (source + 1) % 4,
                "ring edge")
        before, after = snapshots[step]["ranks"], snapshots[step + 1]["ranks"]
        sent = before[source][chunk]
        require(m["values"] == [sent["value"]] and m["contributors"] == [sent["origins"]],
                "send did not use round-start snapshot")
        old, new = before[destination][chunk], after[destination][chunk]
        if step < 3:
            contributors = old["origins"] + sent["origins"]
            require(len(contributors) == step + 2 and len({tuple(x) for x in contributors}) == len(contributors),
                    "reduction contributors")
            require(new["origins"] == sorted(contributors) and new["value"] == old["value"] + sent["value"],
                    "reduction result")
        else:
            require(sent["origins"] == complete[chunk] and new == sent, "gather must only copy full chunk")
    for snapshot in snapshots:
        for row in snapshot["ranks"]:
            for coordinate, cell in enumerate(row):
                src = cell["origins"]
                require(src and all(c == coordinate and r in range(4) for r, c in src), "cell coordinate")
                require(len({tuple(x) for x in src}) == len(src), "duplicate source")
                require(cell["value"] == sum(rows[r][c] for r, c in src), "cell contribution sum")
    require(snapshots[-1]["ranks"] == p["ring"]["all_reduce"], "final snapshot")
    passed("ring_contributions_and_copy")

    expected_remote = {"broadcast": 3, "reduce": 3, "ring": 24, "all_gather": 12,
                       "all_to_all": 12, "variable_all_to_all": 5, "subgroup": 2}
    remote = [m for m in messages if m["remote"]]
    require(Counter(m["phase"] for m in remote) == expected_remote and len(remote) == 61,
            "remote message budget")
    for m in messages:
        require(m["remote"] == (m["src"] != m["dst"]), "local/remote classification")
        require(m["element_count"] == len(m["values"]) == len(m["contributors"]), "message length")
        require(m["payload_bytes"] == 8 * m["element_count"], "payload byte convention")
    require(Counter(m["round"] for m in ring_messages) == {j: 4 for j in range(6)}, "four edges per round")
    for rank in range(4):
        require(sum(m["payload_bytes"] for m in ring_messages if m["src"] == rank) == 48, "ring sent bytes")
        require(sum(m["payload_bytes"] for m in ring_messages if m["dst"] == rank) == 48, "ring received bytes")
    require(sum(m["payload_bytes"] for m in ring_messages) == 192, "group sent bytes")
    passed("message_and_ring_byte_budget")

    require([row[0]["value"] for row in shards] == total, "concatenated reduced shards")
    require([snapshots[3]["ranks"][r][r] for r in range(4)] == [row[0] for row in shards], "ring midpoint")
    passed("midpoint_concatenation")

    means = [fraction_pair(Fraction(x, 4)) for x in total]
    meta = config["weighted_target_example"]
    correct = Fraction(sum(meta["gradient_sums"]), sum(meta["counts"]))
    incorrect = sum((Fraction(g, n) if n else Fraction(0))
                    for g, n in zip(meta["gradient_sums"], meta["counts"])) / 4
    require(means == config["expected_by_hand"]["mean_fractions"], "world means")
    require(fraction_pair(correct) == meta["expected_global_ratio"]
            and fraction_pair(incorrect) == meta["incorrect_rank_mean_with_zero_fill"], "target denominator")
    passed("means_and_target_denominator")
    checks[-1].update(world_mean=means, global_target_mean=fraction_pair(correct),
                      incorrect_rank_mean_with_zero_fill=fraction_pair(incorrect))

    subgroup = p["subgroup"]
    require(subgroup["global_members"] == [1, 3] and subgroup["divisor"] == 2, "subgroup members/divisor")
    require(subgroup["local_to_global"] == [{"local": 0, "global": 1}, {"local": 1, "global": 3}], "rank mapping")
    require(set(subgroup["outputs"]) == {"1", "3"}, "non-member output")
    subtotal = [rows[1][c] + rows[3][c] for c in range(4)]
    for row in subgroup["outputs"].values():
        require(values(row) == subtotal and origins(row) == [[[1, c], [3, c]] for c in range(4)],
                "subgroup contribution identity")
    require(subtotal == total and [fraction_pair(Fraction(x, 2)) for x in subtotal] != means,
            "coincidental sum is not the same group mean")
    passed("subgroup_identity_despite_cancellation")
    checks[-1]["subgroup_mean"] = [fraction_pair(Fraction(x, 2)) for x in subtotal]

    variable, cfg = p["variable_all_to_all"], config["variable_all_to_all"]
    require(len(variable["pairs"]) == 16, "all split pairs, including zeros")
    expected_pairs = [{"src": s, "dst": d, "send_rows": cfg["send_rows"][s][d],
                       "receive_rows": cfg["recv_rows"][d][s]} for s in range(4) for d in range(4)]
    require(variable["pairs"] == expected_pairs and all(x["send_rows"] == x["receive_rows"] for x in expected_pairs),
            "paired splits")
    require([values(row) for row in variable["outputs"]] == cfg["expected_outputs"], "variable outputs/order")
    actual_sources = [tuple(o) for row in variable["outputs"] for c in row for o in c["origins"]]
    expected_sources = [(r, c) for r, row in enumerate(cfg["inputs"]) for c in range(len(row))]
    require(Counter(actual_sources) == Counter(expected_sources), "variable origins conserved")
    vm = [m for m in messages if m["phase"] == "variable_all_to_all"]
    require(sum(m["element_count"] for m in vm if m["remote"]) == 6
            and sum(m["element_count"] for m in vm if not m["remote"]) == 2, "variable row counts")
    passed("variable_split_layout_and_zero_packets")

    rejected = {x["name"]: x for x in report["metadata_rejections"]}
    for name, reason in (("shape_mismatch", "shape"), ("operation_mismatch", "op"),
                         ("split_mismatch", "split pair"), ("semantic_mismatch", "semantic_label")):
        item = rejected[name]
        require(item["rejected"] is True and item["new_messages"] == 0 and reason in item["reason"],
                "metadata precheck evidence")
        passed(name)
    require(len(checks) == config["budget"]["checks"] == 16, "check count")
    return checks


def verify(directory):
    directory = directory.resolve()
    config, current = config_and_sources()
    artifacts = read_json(directory / "artifacts.json")
    require(set(artifacts["files"]) == {"config.json", "source_manifest.json", "report.json"}, "artifact names")
    for name, item in artifacts["files"].items():
        require(identity(directory / name, name) == item, "artifact bytes: " + name)
    require((directory / "config.json").read_bytes() == (HERE / "config.json").read_bytes(), "saved config")
    require(read_json(directory / "source_manifest.json") == current, "source identity")
    report = read_json(directory / "report.json")
    require(report["status"] == "complete" and report["failure"] is None, "completed report")
    require(report["source_manifest_sha256"] == sha(directory / "source_manifest.json"), "report source binding")
    require(check_saved(config, report) == report["checks"], "checks from saved values")
    return {"status": "verified", "new_simulations": 0, "real_collectives": 0,
            "checks": 16, "report_sha256": sha(directory / "report.json")}


def execute(directory):
    config, source_manifest = config_and_sources()
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "config.json").write_bytes((HERE / "config.json").read_bytes())
    write_json(directory / "source_manifest.json", source_manifest)
    report = {"schema": "collectives-report-v1", "status": "running", "current_stage": "initialised",
              "source_manifest_sha256": sha(directory / "source_manifest.json"),
              "planned": config["budget"], "actual": {"simulations_attempted": 1, "simulations_completed": 0,
              "real_collectives": 0, "training_updates": 0, "random_draws": 0, "timing_samples": 0},
              "environment": {"python": sys.version}, "calls": [], "phases": {}, "messages": [],
              "ring_snapshots": [], "metadata_rejections": [], "checks": [], "failure": None}
    save = lambda: write_json(directory / "report.json", report)
    save()
    try:
        spec = importlib.util.spec_from_file_location("collective_message_diagrams", HERE / "mechanisms.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        functions = (module.broadcast, module.reduce_to_root, module.ring, module.all_gather_originals,
                     module.all_to_all_equal, module.all_to_all_variable, module.subgroup_sum)
        for name, function in zip(PHASES, functions):
            record = {"name": name, "attempted": 1, "completed": 0}
            report["calls"].append(record)
            report["current_stage"] = name
            save()
            messages = module.Messages(name, report["messages"])
            extra = {"snapshots": report["ring_snapshots"]} if name == "ring" else {}
            result = function(config, messages, **extra)
            record["completed"] = 1
            report["phases"][name] = result
            save()
        report["current_stage"] = "metadata_prechecks"
        record = {"name": "metadata_prechecks", "attempted": 1, "completed": 0}
        report["calls"].append(record)
        save()
        module.metadata_rejections(report["metadata_rejections"])
        receive = [row[:] for row in config["variable_all_to_all"]["recv_rows"]]
        receive[2][0] = 1
        try:
            module.check_splits(config["variable_all_to_all"]["send_rows"], receive)
        except ValueError as error:
            report["metadata_rejections"].append({"name": "split_mismatch", "rejected": True,
                                                  "reason": str(error), "new_messages": 0})
        else:
            raise ValueError("bad split description was accepted")
        record["completed"] = 1
        report["actual"]["simulations_completed"] = 1
        report["current_stage"] = "checks"
        save()
        check_saved(config, report, report["checks"])
        require(config_and_sources()[1] == source_manifest, "source changed during run")
        report["status"], report["current_stage"] = "complete", "complete"
        save()
        write_json(directory / "artifacts.json", {"schema": "collectives-artifacts-v1",
                   "files": {n: identity(directory / n, n)
                             for n in ("config.json", "source_manifest.json", "report.json")}})
    except Exception as error:
        report["status"] = "failed"
        report["failure"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        save()
        raise
    return {"status": "complete", "simulations": 1, "remote_messages": 61, "ring_snapshots": 7, "checks": 16}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    result = verify(args.verify) if args.verify is not None else execute(args.output.resolve())
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
