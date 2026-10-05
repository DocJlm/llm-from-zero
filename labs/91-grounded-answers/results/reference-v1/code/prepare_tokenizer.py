"""Verify four pinned tokenizer/config files; download only with --download.

Exclusive-write downloader adapted from this book's Lab90 prepare_model.py.
It does not install dependencies or fetch any model weights.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = {"config.json", "generation_config.json", "tokenizer_config.json", "tokenizer.json"}


def verify(raw, spec):
    if len(raw) != spec["bytes"] or hashlib.sha256(raw).hexdigest() != spec["sha256"]:
        raise ValueError("file_hash_mismatch: " + spec["path"])


def download_one(url, target, spec, opener=urllib.request.urlopen):
    if target.exists():
        raise FileExistsError(target)
    request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero/Lab91"})
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary, created = None, False
    try:
        with tempfile.NamedTemporaryFile(prefix="lab91-", suffix=".part", dir=target.parent, delete=False) as scratch:
            temporary = Path(scratch.name)
            total = 0
            with opener(request, timeout=45) as response:
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > spec["bytes"]:
                        raise ValueError("download_too_large")
                    scratch.write(chunk)
        verify(temporary.read_bytes(), spec)
        with target.open("xb") as destination:
            created = True
            with temporary.open("rb") as source:
                shutil.copyfileobj(source, destination)
        verify(target.read_bytes(), spec)
    except Exception:
        if created:
            target.unlink(missing_ok=True)  # Only this call's new incomplete target.
        raise
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)  # Only this call's unique temporary file.


def prepare(download=False):
    frozen = json.loads((ROOT / "research/application-rag-fixtures-freeze-v1.json").read_bytes())
    spec = next(b for b in frozen["files"] if b["path"] == "labs/91-grounded-answers/config.json")
    raw = (ROOT / spec["path"]).read_bytes()
    verify(raw, spec)
    config = json.loads(raw)
    model = config["model"]
    if model["id"] != "Qwen/Qwen3-0.6B" or model["revision"] != "c1899de289a04d12100db370d81485cdf75e47ca":
        raise ValueError("unexpected_model_revision")
    rows = config["model_files"]
    if len(rows) != 4 or {Path(b["path"]).name for b in rows} != NAMES:
        raise ValueError("unexpected_file_set")
    directory = (ROOT / model["directory"]).resolve()
    if not directory.is_relative_to(ROOT) or directory == ROOT:
        raise ValueError("directory_outside_root")
    missing, results = [], []
    for spec in rows:
        target = (ROOT / spec["path"]).resolve()
        if target.parent != directory:
            raise ValueError("file_outside_model_directory")
        if target.exists():
            verify(target.read_bytes(), spec)
            results.append({**spec, "action": "verified_existing"})
        else:
            missing.append((spec, target))
    if missing and not download:
        raise FileNotFoundError("Missing pinned files: " + ", ".join(p.name for _, p in missing))
    for spec, target in missing:
        url = f"https://huggingface.co/{model['id']}/resolve/{model['revision']}/{target.name}"
        download_one(url, target, spec)
        results.append({**spec, "action": "downloaded_and_verified", "url": url})
    return {"files": results, "download_enabled": download, "weights_downloaded": False,
            "model_forward": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--download", action="store_true", help="Fetch missing pinned config/tokenizer files")
    args = parser.parse_args()
    print(json.dumps(prepare(args.download), ensure_ascii=False, indent=2))
