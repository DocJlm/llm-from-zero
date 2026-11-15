"""Fetch or verify the pinned processor materials and optional full D02 checkpoint."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/107-video-time-evidence"


def read(path):
    return json.loads(path.read_bytes())


def verify(path, size, digest):
    if path.stat().st_size != size:
        raise ValueError(f"Wrong size for {path.name}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Wrong SHA-256 for {path.name}")


def prepare(path, url, size, digest, fetch):
    if fetch and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            with urlopen(url, timeout=180) as response, temporary.open("wb") as stream:
                shutil.copyfileobj(response, stream, 1024*1024)
            verify(temporary, size, digest)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    else:
        verify(path, size, digest)


def finite_model_sources(fetch):
    videomae = read(LAB/"videomae-c1-inputs-v1.json")["sources"]
    timesformer = read(ROOT/"research/manifests/multimodal-video-timesformer-code-v1.json")
    for row in videomae + timesformer["files"]:
        prepare(ROOT/row["path"], row["url"], row["bytes"], row["sha256"], fetch)
    package = read(ROOT/"research/manifests/multimodal-video-timesformer-runtime-v1.json")
    wheel = package["wheel"]
    prepare(ROOT/wheel["path"], package["wheel_url"], wheel["bytes"], wheel["sha256"], fetch)
    with ZipFile(ROOT/wheel["path"]) as archive:
        for row in package["files"]:
            path = ROOT/row["path"]
            name = path.relative_to(ROOT/package["isolated_package_root"]).as_posix()
            if fetch and not path.exists():
                data = archive.read(name)
                if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
                    raise ValueError("Wheel member differs: " + name)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(data)
            verify(path, row["bytes"], row["sha256"])
    print("Verified finite-model inputs:", len(videomae), "VideoMAE sources,", len(timesformer["files"]),
          "TimeSformer sources,", len(package["files"]), "wheel members")


def main(weights, fetch, finite):
    model = read(LAB/"d-plan-v1.json")["models"]["qwen3vl_2b"]
    receipt = read(ROOT/"research/video-qwen3vl-c2-freeze-acceptance-v1.json")
    base = f"https://huggingface.co/{model['model_id']}/resolve/{model['revision']}/"
    for row in receipt["model"]["runtime_small_files"]:
        dest = ROOT / row["path"]
        prepare(dest, base + dest.name, row["bytes"], row["sha256"], fetch)
    source_base = "https://raw.githubusercontent.com/huggingface/transformers/" + model["transformers_commit"] + "/src/"
    sources = receipt["runtime_sources"] + [read(ROOT/"research/manifests/multimodal-video-qwen3vl-c2-runtime-source-v1.json")]
    for row in sources:
        prepare(ROOT/row["path"], source_base+row["installed_distribution_relative"], row["bytes"], row["sha256"], fetch)
    if weights:
        row = model["weight"]
        prepare(weights, base+row["filename"], row["declared_bytes"], row["upstream_lfs_sha256"], fetch)
    if finite:
        finite_model_sources(fetch)
    print("Verified", len(receipt["model"]["runtime_small_files"]), "model files,", len(sources), "processor source files; full weights:", bool(weights))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, help="Optional local filename for the 4.26 GB model.safetensors")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--finite", action="store_true", help="Also prepare the C1 and C3 finite CPU experiments")
    args = parser.parse_args()
    main(args.weights, args.fetch, args.finite)
