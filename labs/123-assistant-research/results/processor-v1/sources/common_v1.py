"""Small research I/O and checked imports; old Lab96/114 files remain untouched."""
import hashlib
import importlib
import json
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
LEGACY = ROOT / "labs/96-assistant-delivery/src"
MEDIA = ROOT / "labs/114-multimodal-evidence"


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs)


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def write_rows(path, rows):
    with Path(path).open("xb") as stream:
        for row in rows:
            stream.write(canonical(row) + b"\n")


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def identity(path, base=ROOT):
    path = Path(path)
    raw = path.read_bytes()
    return {"path": path.relative_to(base).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


def new_output(path):
    path = Path(path).resolve()
    require(not path.exists(), "output already exists")
    path.mkdir(parents=True, exist_ok=False)
    return path


def checked_imports():
    lock = read(LAB / "source-lock-v1.json")
    require(lock["schema"] == "lab123-source-lock-v1", "source lock schema")
    for entry in lock["files"]:
        path = (ROOT / entry["path"]).resolve()
        require(path.is_relative_to(ROOT), "source path escape")
        require(identity(path) == entry, "source changed: " + entry["path"])
    sys.path.insert(0, str(LEGACY))
    sys.path.insert(0, str(MEDIA))
    modules = {}
    for name, parent in [
        ("llm_study_assistant.retrieval", LEGACY),
        ("llm_study_assistant.resources", LEGACY),
        ("import_bundle_v1", MEDIA),
        ("packet_v4", MEDIA),
    ]:
        module = importlib.import_module(name)
        require(Path(module.__file__).resolve().is_relative_to(parent), "shadowed import: " + name)
        modules[name.rsplit(".", 1)[-1]] = module
    return modules


def verify_manifest(folder):
    folder = Path(folder).resolve()
    manifest = read(folder / "manifest.json")
    names = [entry["path"] for entry in manifest["files"]]
    require(len(names) == len(set(names)), "duplicate manifest path")
    for entry in manifest["files"]:
        path = (folder / entry["path"]).resolve()
        require(path.is_relative_to(folder), "manifest path escape")
        require(identity(path, folder) == entry, "prepared file changed: " + entry["path"])
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*")
              if p.is_file() and p != folder / "manifest.json"}
    require(actual == set(names), "prepared file set changed")
    return manifest


def current_documents(documents, heads):
    """Version filtering precedes the unchanged ACL and BM25 statistics."""
    keys = [(d["doc_id"], d["revision"]) for d in documents]
    require(len(keys) == len(set(keys)), "duplicate document revision")
    selected = [d for d in documents if heads.get(d["doc_id"]) == d["revision"]]
    require({d["doc_id"] for d in selected} == set(heads), "missing current revision")
    return selected
