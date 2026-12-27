"""Regenerate Lab155 supervision in RAM, compare it with manifests and Git blob IDs."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
import json
import os
import subprocess
import sys

PIN = "7ea56f6fd49b26f72dc74efd662902406af691a1"
ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/155-doorway-world"
OUT = Path(__file__).with_suffix(".json")
sys.path.insert(0, str(LAB))
os.environ.update(OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
from doorway_world.data import plan, all_cameras, scene, render, K, check_pair, np
from doorway_world.io import arrays_bytes


def sha(data):
    return sha256(data).hexdigest()


def generate(row):
    views_by_branch = []
    results = []
    cams = all_cameras()
    assert len(cams) == 26
    for branch in range(2):
        views = [render(scene(row["parameters"], branch), K, t) for t in cams.values()]
        assert all(v["valid"].all() for v in views)
        views_by_branch.append(views[:2])
        data = arrays_bytes({k: np.stack([v[k] for v in views]) for k in views[0]})
        oid = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        name = f"truth/{row['group']}-branch{branch}.npz"
        results.append((name, len(data), oid, sha(data)))
    return row["split"], check_pair(*views_by_branch), results


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify(profile, folder, pool):
    folder = LAB / folder
    prefix = folder.relative_to(ROOT).as_posix() + "/"
    gen = json.loads((folder / "generation.json").read_bytes())
    for name, expected in gen["generator_sources"].items():
        assert sha((LAB / "doorway_world" / name).read_bytes()) == expected, name
    raw = git("show", PIN + ":" + prefix + "manifest.json")
    assert raw == (folder / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    expected = {e["path"]: e for e in manifest["files"]
                if e["path"].startswith("truth/") and e["path"].endswith(".npz")}
    ids = {}
    for line in git("ls-tree", "-rz", PIN, "--", prefix + "truth").decode().rstrip("\0").split("\0"):
        mode, p = line.split("\t", 1)
        if p.endswith(".npz"):
            ids[p.removeprefix(prefix)] = mode.split()[2]
    rows = plan(profile)
    assert manifest["profile"] == gen["profile"] == profile
    assert set(expected) == set(ids) and len(ids) == gen["worlds"] == 2 * len(rows)
    assert len(rows) == manifest["groups"] == gen["pairs"]
    active = set()
    fractions = []
    splits = Counter()
    size = 0
    trace = sha256()
    for split, fraction, pair in pool.map(generate, rows):
        splits[split] += 1
        fractions.append(fraction)
        for path, length, oid, h in pair:
            assert path not in active and ids[path] == oid, path
            assert length == expected[path]["bytes"] and h == expected[path]["sha256"], path
            active.add(path)
            size += length
            trace.update(json.dumps([path, length, oid, h]).encode() + b"\n")
    assert splits == manifest["splits"] and active == set(ids)
    assert gen["analytic_renders"] == len(active) * 26
    result = dict(profile=profile, pairs=splits, files=len(active), bytes=size, manifest=sha(raw),
                  renders=len(active)*26, minimumC1ShelfFraction=min(fractions), sequence=trace.hexdigest())
    print(profile, result, flush=True)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with ProcessPoolExecutor(max_workers=3) as workers:
        results = [verify(k, p, workers) for k, p in [
            ("diagnostic", "data-diagnostic-v1"), ("cpu-v1", "data-cpu-v1")]]
    assert sum(v["files"] for v in results) == 536
    report = dict(tree=PIN, numpy=np.__version__, profiles=results)
    if OUT.exists():
        assert json.loads(OUT.read_bytes()) == report
    else:
        with OUT.open("xb") as f:
            f.write((json.dumps(report, indent=2) + "\n").encode())
