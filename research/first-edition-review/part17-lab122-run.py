"""Extract fixed Lab122 V2 and replay only its authored CPU experiments into fresh directories."""
from pathlib import Path
from zipfile import ZipFile
import os
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

LAB = Path("labs/122-capability-project")
SHA = "4eb6e72f5b5588b44a5985e7f7fafc698d3d2fd3ebc05441e7dc342923e7aacc"
ZIP = ROOT/"docs/public"/LAB/"capability-project-v2.zip"
RUNS = Path("results/cpu-stage-v1")
SCORED = Path("results/generation-stage-v1/scored")


def stage(dst):
    assert digest(ZIP) == SHA
    dst.mkdir(parents=True)
    with ZipFile(ZIP) as z:
        assert z.testzip() is None and len(z.namelist()) == 538
        index = dst/"MANIFEST.json"
        index.write_bytes(z.read(index.name))
        rows = read(index)["files"]
        assert len(rows) == 537 and len(set(z.namelist())) == 538
        assert {r["path"] for r in rows} | {index.name} == set(z.namelist())
        for r in rows:
            name = r["path"]
            path = (dst/name).resolve()
            assert path.is_relative_to(dst)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(z.read(name))
            assert path.stat().st_size == r["bytes"] and digest(path) == r["sha256"]
            if name in ("START.txt", "SOURCES.txt"):
                assert r["source"] is None
            else:
                assert r["source"] == name and digest(ROOT/name) == r["sha256"]
    selected = read(dst/LAB/SCORED/"selection-before-scoring.json")
    assert selected["generation_source_sha256"] == digest(dst/LAB/"cpu_generate_v1.py")
    assert selected["scorer_sha256"] == digest(dst/LAB/"task_v1.py")
    names = ["base"] + [f"{kind}-{seed}" for kind in ("full", "lora") for seed in range(17081,17084)]
    assert names == [c["name"] for c in selected["checkpoints"]]
    for c in selected["checkpoints"]:
        folder = dst/LAB/RUNS/c["name"]
        r = read(folder/"run.json")
        entry = r["checkpoints"][-1]
        assert entry["step"] == (64 if c["name"]=="base" else 12)
        assert digest(folder/entry["path"]) == entry["sha256"] == c["sha256"]
        assert r["identity"] == c["identity"]
    return dict(archive=SHA, manifest=digest(index), members=538, source_files=535,
                selection=digest(dst/LAB/SCORED/"selection-before-scoring.json"),
                checkpoints={c["name"]: c["sha256"] for c in selected["checkpoints"]})


def execute(dst):
    receipt = stage(dst)
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1",
               OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    receipt["launcher"] = digest(Path(__file__))
    receipt["executions"] = []
    for tag, args in [("reader", ["reader_check_v1.py", "--output","reader"]),
                      ("full", ["cpu_generate_v1.py","--runs",str((LAB/RUNS).as_posix()),"--output","full"])]:
        cmd = ["-E", "-B", "-X", "utf8", (LAB/args[0]).as_posix(), *args[1:]]
        log = dst/(tag+".log")
        print(tag, "started", flush=True)
        with log.open("xb") as f:
            proc = subprocess.run([sys.executable, *cmd], cwd=dst, env=env, stdout=f, stderr=subprocess.STDOUT)
        receipt["executions"].append(dict(command=cmd, exit=proc.returncode, log=digest(log)))
        write(dst/"receipt.json", receipt)
        print(log.read_text(encoding="utf8")[-620:], flush=True)
        proc.check_returncode()


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("run with assertions")
    execute(Path(sys.argv[1]).resolve())
