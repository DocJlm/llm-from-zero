"""Inspect the four local checkpoints in a trusted, fixed Lab 121 run. No optimizer steps."""
from collections import Counter
import json
from pathlib import Path
import pickletools
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/121-small-lm-project"
RUN = LAB/"results/ddp-cpu-v2"
sys.path.insert(0, str(LAB))
from audit_cpu_v1 import equal
from audit_distributed_v1 import audit
from run_cpu_pair import PREPARED, MANIFEST, digest, write


def read(file):
    return json.loads(file.read_bytes())


def archive(a, b):
    info = []
    with ZipFile(a) as left, ZipFile(b) as right:
        assert left.namelist() == right.namelist()
        names = left.namelist()
        assert left.testzip() is None and right.testzip() is None
        changed = [n for n in names if left.read(n) != right.read(n)]
        for z in (left, right):
            data = z.read("archive/data.pkl")
            strings = Counter(v for k, v, _ in pickletools.genops(data) if k.name == "BINUNICODE")
            info.append(dict(metadata_bytes=len(data), update_literals=strings["update"]))
        return dict(member_count=len(names), changed_members=changed, metadata=info)


def compare():
    stage = read(RUN/"stage.json")
    assert stage["added_launcher"] == digest(LAB/"run_cpu_pair.py")
    assert all(digest(LAB/k) == v for k, v in stage["from_v3"].items())
    assert digest(PREPARED/"manifest.json") == MANIFEST
    assert all(read(RUN/(s+"-exit.json")) == [0, 0] for s in ["continuous", "prefix", "resumed"])
    assert all(not f.read_bytes() for f in RUN.glob("*.stderr"))
    reports = [read(RUN/name/"run.json") for name in ["continuous", "prefix", "resumed"]]
    assert [(r["start_update"], r["new_updates"], r["new_target_presentations"])
            for r in reports] == [(0, 4, 256), (0, 2, 128), (2, 2, 128)]
    assert all(r["identity"] == reports[0]["identity"] and not r["GPU_used"]
               and not r["scientific_effect_claim"] and not r["confirmation_scored"] for r in reports)
    assert str(torch.__version__) == reports[0]["identity"]["torch"]
    with TemporaryDirectory() as tmp:
        assert audit(RUN, PREPARED, Path(tmp)/"audit.json") == read(RUN/"audit.json")
    boundaries = read(RUN/"boundaries.json")
    records = []
    limit = (PREPARED/"train-retain.u16").stat().st_size//2 - 8
    for step, other, row in zip((2, 4), ("prefix", "resumed"), boundaries, strict=True):
        assert (step, other) == (row["step"], row["other"])
        a, b = [RUN/n/f"checkpoint-{step:06d}.pt" for n in ("continuous", other)]
        for f, key in [(a, "continuous_sha256"), (b, "other_sha256")]:
            assert digest(f) == row[key] == read(f.with_suffix(".json"))["sha256"]
        data = archive(a, b)
        x, y = [torch.load(f, weights_only=True, map_location="cpu") for f in (a, b)]
        assert equal(x, y) and set(x) == set(row["equal"]) and all(row["equal"].values())
        assert x["completed_updates"] == step and x["target_presentations"] == step*64
        samples = []
        for rank in range(2):
            g = torch.Generator()
            g.set_state(y["ranks"][rank]["sampler_rng"])
            def pair():
                return torch.randint(limit, (2,), generator=g).tolist()
            restored = [pair(), pair()]
            g.manual_seed(17 + 1000003 + rank*1009)
            reset = [pair(), pair()]
            hist = reports[0]["history"]
            assert reset == hist[0]["window_starts_by_rank"][rank] and reset != restored
            if step == 2:
                assert restored == hist[2]["window_starts_by_rank"][rank]
            else:
                assert restored[0] == read(RUN/"audit.json")["next_starts_by_rank"][rank]
            samples.append(dict(rank=rank, restored=restored, reset=reset))
        # Negative controls affect only these in-memory copies. No writes to the checkpoints.
        y["ranks"].reverse()
        assert equal(x["model"], y["model"]) and not equal(x, y)
        y["ranks"].reverse()
        slot = next(iter(y["optimizer"]["state"].values()))
        slot["step"].add_(1)
        assert equal(x["model"], y["model"]) and not equal(x, y)
        records.append(dict(**row, **data, samples=samples))
    return dict(inputs={f.relative_to(RUN).as_posix(): digest(f) for f in sorted(RUN.rglob("*")) if f.is_file()},
                controller=digest(LAB/"run_cpu_pair.py"), comparison=digest(Path(__file__)),
                swapped_ranks_detected=True, advanced_optimizer_counter_detected=True,
                additional_training_updates=0, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = compare()
    dest = Path(__file__).with_suffix(".json")
    if dest.exists():
        assert read(dest) == result
    else:
        write(dest, result)
    print(json.dumps(result["records"]))
