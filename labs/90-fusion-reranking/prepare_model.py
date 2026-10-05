"""Prepare only the six pinned Lab90 model files; never overwrite an existing file."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = {"config.json", "tokenizer_config.json", "special_tokens_map.json",
         "tokenizer.json", "sentencepiece.bpe.model", "model.safetensors"}


class PreparationError(Exception):
    pass


def inspect(path, row):
    if not path.is_file():
        raise PreparationError("missing_file: " + path.name)
    digest = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            count += len(chunk)
            digest.update(chunk)
    if count != row["bytes"] or digest.hexdigest() != row["sha256"]:
        raise PreparationError("existing_file_mismatch: " + path.name)
    return {"name": path.name, "bytes": count, "sha256": digest.hexdigest()}


def download_one(url, target, row, opener=urllib.request.urlopen):
    if target.exists():
        raise PreparationError("target_already_exists: " + target.name)
    request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero/Lab90"})
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    created_target = False
    try:
        with tempfile.NamedTemporaryFile(prefix="lab90-", suffix=".part", dir=target.parent, delete=False) as scratch:
            temporary = Path(scratch.name)
            total = 0
            digest = hashlib.sha256()
            with opener(request, timeout=45) as response:
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > row["bytes"]:
                        raise PreparationError("download_oversize: " + target.name)
                    digest.update(chunk)
                    scratch.write(chunk)
        if total != row["bytes"] or digest.hexdigest() != row["sha256"]:
            raise PreparationError("download_hash_mismatch: " + target.name)
        # Exclusive creation also protects a destination created by another process meanwhile.
        with target.open("xb") as destination:
            created_target = True
            with temporary.open("rb") as source:
                shutil.copyfileobj(source, destination)
        result = inspect(target, row)
        return {**result, "action": "downloaded_and_verified", "source_url": url}
    except Exception:
        if created_target:
            target.unlink(missing_ok=True)  # Only this invocation's new, incomplete destination.
        raise
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)  # Only this invocation's uniquely named scratch file.


def prepare(model, root=ROOT, check_only=False, opener=urllib.request.urlopen):
    root = Path(root).resolve()
    directory = (root / model["directory"]).resolve()
    if not directory.is_relative_to(root) or directory == root:
        raise PreparationError("directory_outside_workspace")
    if model["id"] != "BAAI/bge-reranker-base" or model["revision"] != "2cfc18c9415c912f9d8155881c133215df768a70":
        raise PreparationError("unexpected_model_revision")
    rows = model["file_bindings"]
    if len(rows) != 6 or {Path(row["path"]).name for row in rows} != NAMES:
        raise PreparationError("unexpected_file_set")
    targets = []
    for row in rows:
        target = (root / row["path"]).resolve()
        if target.parent != directory:
            raise PreparationError("file_outside_model_directory")
        if type(row["bytes"]) is not int or row["bytes"] <= 0:
            raise PreparationError("invalid_expected_size")
        targets.append((row, target))
    results, missing = [], []
    # Verify all existing files first. A corrupt cache is never silently repaired or overwritten.
    for row, target in targets:
        if target.exists():
            results.append({**inspect(target, row), "action": "verified_existing"})
        else:
            missing.append((row, target))
    if check_only and missing:
        raise PreparationError("missing_files: " + ", ".join(target.name for _, target in missing))
    for row, target in missing:
        url = f"https://huggingface.co/{model['id']}/resolve/{model['revision']}/{target.name}"
        results.append(download_one(url, target, row, opener))
    return {"model_id": model["id"], "revision": model["revision"], "files": sorted(results, key=lambda r:r["name"]),
            "check_only": check_only, "model_forward": False, "training": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--check-only", action="store_true", help="Verify local files without downloading anything")
    args = parser.parse_args()
    model = json.loads((HERE / "config.json").read_text(encoding="utf-8"))["model"]
    try:
        result = prepare(model, check_only=args.check_only)
    except Exception as error:
        parser.exit(1, type(error).__name__ + ": " + str(error) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
