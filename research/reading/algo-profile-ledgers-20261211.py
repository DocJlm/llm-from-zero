"""Recheck three course diagrams against their fixed executable examples and one small-model boundary."""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
UPSTREAM = ROOT / ".references/datawhalechina/llm-algo-leetcode"
SAMPLES = (
    ("objects", "00_Prerequisites/18_Memory_Profiling_and_Optimization.ipynb", [2, 6, 8, 10]),
    ("evidence", "00_Prerequisites/20_Profiling_and_Memory_Ledger.ipynb", [4, 6, 8]),
    ("sharding", "01_Hardware_Math_and_Systems/06_VRAM_Calculation_and_ZeRO.ipynb", [3, 4, 7, 8, 10, 11, 13]),
)


def run():
    manifest = json.loads((ROOT / "research/manifests/datawhalechina--llm-algo-leetcode.json").read_bytes())
    blobs = {row["path"]: row["blob_sha"] for row in manifest["files"]}
    figures = json.loads((ROOT / ".references/algo-profile-figures-20261211/rendered.json").read_bytes())
    result = {"upstream_commit": manifest["commit"], "files": {}}
    spaces = {}
    for key, path, positions in SAMPLES:
        raw = (UPSTREAM / path).read_bytes()
        blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        assert blob == blobs[path]
        cells = json.loads(raw)["cells"]
        figure, = [row for row in figures if "../" + row["path"] in "".join(cells[0]["source"])]
        assert figure["blob"] == blobs[figure["path"]]
        space = {}
        for index in positions:
            assert cells[index]["cell_type"] == "code"
            with redirect_stdout(StringIO()):
                exec(compile("".join(cells[index]["source"]), f"{path}#cell-{index}", "exec"), space)
        spaces[key] = space
        result["files"][key] = dict(path=path, cells=positions, notebook_sha256=sha256(raw).hexdigest(), blob=blob, figure=figure)

    obj = spaces["objects"]
    assert obj["param_count"] == 512*1024 + 1024 + 1024*512 + 512
    assert [r["effective_batch"] for r in obj["configs"]] == [16, 16]
    assert [r["activation_peak_mb"] for r in obj["configs"]] == [1.0, .25]
    assert [r["forward_backward_rounds"] for r in obj["configs"]] == [1, 4]
    assert obj["loss_bucket"][0].grad_fn is not None and isinstance(obj["scalar_bucket"][0], float)
    assert not obj["pred"].requires_grad and obj["detached"].grad_fn is None
    result["objects"] = dict(parameters=obj["param_count"], microbatches=obj["configs"],
                             checkpoint_model=obj["rows"], held_loss_has_graph=True, saved_scalar_type="float",
                             no_grad_requires_grad=False, detached_requires_grad=False)

    evidence = spaces["evidence"]
    calc = evidence["memory_ledger"]
    small = []
    for args in [(54, 8, 8, 16, 0), (5242, 1, 0, 0, 0), (5243, 1, 0, 0, 0)]:
        byte_total = args[0] * sum(args[1:4]) + args[4]
        try:
            value = calc(*args)
        except ZeroDivisionError:
            assert byte_total < .005 * 1024**2
            small.append(dict(bytes=byte_total, outcome="ZeroDivisionError"))
        else:
            assert byte_total >= .005 * 1024**2
            small.append(dict(bytes=byte_total, outcome="returned", display_mib=value["total_mb"]))
    assert [r["outcome"] for r in small] == ["ZeroDivisionError", "ZeroDivisionError", "returned"]
    assert evidence["hotspots"][0]["name"] == "backward" and evidence["hotspots"][0]["share_pct"] == round(74/182*100, 1)
    result["evidence"] = dict(hotspots=evidence["hotspots"], example=evidence["ledger"], rounded_denominator=small)

    sharding = spaces["sharding"]
    ledger = [sharding["calculate_zero_memory"](7, stage, 8, "bf16", "adam") for stage in range(4)]
    assert ledger == [112, 38.5, 26.25, 14]
    result["sharding"] = dict(per_rank_decimal_gb=ledger, sizing=sharding["strategies"])
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    data = run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
    print(data["evidence"]["rounded_denominator"], data["sharding"]["per_rank_decimal_gb"])
