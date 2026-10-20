"""Local identities and fixed data loading for the public research entrypoints."""
from pathlib import Path
import hashlib
import json
import platform
import torch
from task_v1 import load_json, require
from public_protocol_v1 import runtime_versions

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ROW_FILES = [f"{family}-{split}.jsonl" for family in ["new", "old"]
             for split in ["train", "validation", "confirmation"]]
COMMON_SOURCES = [
    "public_io_v1.py", "public_engine_v1.py", "public_evaluate_v1.py", "public_model_v1.py",
    "public_steps_v1.py", "public_protocol_v1.py", "task_v1.py", "contract-v1.json",
    "public-contract-v1.json", "public-pipeline-contract-v1.json", "public-source-lock-v1.json",
    "public_train_v1.py", "public_select_v1.py", "public_confirm_v1.py",
]


def digest_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8*1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    with Path(path).open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())


def append_json(path, value):
    with Path(path).open("ab") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, allow_nan=False)+"\n").encode())
        stream.flush()


def identity(path):
    path = Path(path)
    return {"path": str(path.resolve()), "bytes": path.stat().st_size, "sha256": digest_file(path)}


def verify_file(entry):
    path = Path(entry["path"])
    require(path.is_file() and path.stat().st_size == entry["bytes"]
            and digest_file(path) == entry["sha256"], "bound file identity changed")
    return path


def contracts():
    return (load_json((HERE/"contract-v1.json").read_bytes())["research"],
            load_json((HERE/"public-pipeline-contract-v1.json").read_bytes()))


def verify_prepared(directory, expected_sha):
    directory = Path(directory).resolve()
    require(digest_file(directory/"manifest.json") == expected_sha, "tokenized manifest external SHA")
    actual = load_json((directory/"manifest.json").read_bytes())
    reference_path = HERE/"results/public-foundations-v2/prepared/manifest.json"
    _, pipeline = contracts()
    require(digest_file(reference_path) == pipeline["reference_prepared_manifest_sha256"], "frozen reference manifest")
    reference = load_json(reference_path.read_bytes())
    require(actual["schema"] == reference["schema"]
            and actual["original_manifest_sha256"] == reference["original_manifest_sha256"]
            and actual["tokenizer_assets"] == reference["tokenizer_assets"], "tokenized provenance")
    require(actual["runtime"]["transformers"] == "4.57.3" and actual["runtime"]["tokenizers"] == "0.22.1",
            "tokenizer preparation versions")
    expected_names = set(ROW_FILES+["report.json", "examples.json"])
    entries = actual["files"]
    require(len(entries) == len(expected_names) and {r["path"] for r in entries} == expected_names, "tokenized inventory")
    require({p.name for p in directory.iterdir()} == expected_names | {"manifest.json"}, "tokenized directory inventory")
    for row in entries:
        path = directory/row["path"]
        require(not path.is_symlink() and path.stat().st_size == row["bytes"]
                and digest_file(path) == row["sha256"], "tokenized member identity")
        if row["path"] in ROW_FILES:
            fixed = next(r for r in reference["files"] if r["path"] == row["path"])
            require(row == fixed, "study rows differ from frozen experiment")
    require(actual["sources"] == reference["sources"], "producer source version")
    for name, sha in actual["sources"].items():
        require(Path(name).name == name and digest_file(HERE/name) == sha, "current producer source differs")
    return directory


def read_rows(directory, role):
    require(role+".jsonl" in ROW_FILES, "data role")
    return [load_json(line) for line in (Path(directory)/(role+".jsonl")).read_bytes().splitlines()]


def common_identity(prepared_sha, world_size, device_names):
    require(type(world_size) is int and world_size in [1, 2, 4, 8], "world size")
    versions = runtime_versions()
    lock = load_json((HERE/"public-source-lock-v1.json").read_bytes())
    return {
        "purpose": "public-research-v1", "model_repository": lock["repository"],
        "model_revision": lock["revision"], "weight_sha256": lock["weight_artifact"]["lfs"]["sha256"],
        "prepared_manifest_sha256": prepared_sha, "world_size": world_size,
        "device_names": device_names, "runtime": {**versions, "python": platform.python_version(),
        "cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version()},
        "precision": "FP32 parameters/Adam, BF16 CUDA autocast, no TF32",
        "sources": {name: digest_file(HERE/name) for name in COMMON_SOURCES},
    }


def current_sources_match(cohort, require_runtime=True):
    require(cohort["purpose"] == "public-research-v1", "public study identity required")
    require(set(cohort["sources"]) == set(COMMON_SOURCES), "complete source set")
    for name, sha in cohort["sources"].items():
        require(digest_file(HERE/name) == sha, "study source has changed: "+name)
    if require_runtime:
        versions = runtime_versions()
        require(versions == {k: cohort["runtime"][k] for k in versions}
                and platform.python_version() == cohort["runtime"]["python"]
                and torch.version.cuda == cohort["runtime"]["cuda"]
                and torch.backends.cudnn.version() == cohort["runtime"]["cudnn"],
                "current runtime differs from study")
