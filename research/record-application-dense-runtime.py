"""Record actual install, bounded source reading identities, tokenizer correction and weight header."""
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def identity(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


requested = read("research/application-dense-runtime-resolution.json")
installed = read(".references/application-dense-runtime/install-v1.json")
install_by_name = {row["metadata"]["name"].lower(): row for row in installed["install"]}
for row in requested["packages"]:
    actual = install_by_name[row["name"].lower()]
    assert actual["metadata"]["version"] == row["version"] == version(row["name"])
    assert actual["download_info"]["archive_info"]["hashes"]["sha256"] == row["sha256"]
prep = read(".references/application-dense-runtime/preparation-v1.json")
weights = read(".references/application-dense-sources/weights-acquisition-v1.json")
weight_path = ROOT / weights["path"]
with weight_path.open("rb") as stream:
    header_length = int.from_bytes(stream.read(8), "little")
    assert 0 < header_length < 1024 * 1024
    header = json.loads(stream.read(header_length))
assert weight_path.stat().st_size == weights["bytes"]
tensors = {k:v for k,v in header.items() if k != "__metadata__"}
byte_widths = {"F32": 4, "I64": 8}
elements = {}
for name, tensor in tensors.items():
    count = math.prod(tensor["shape"])
    begin, end = tensor["data_offsets"]
    assert end - begin == count * byte_widths[tensor["dtype"]]
    elements[tensor["dtype"]] = elements.get(tensor["dtype"], 0) + count
assert max(v["data_offsets"][1] for v in tensors.values()) + 8 + header_length == weights["bytes"]
selected_shapes = {k:v["shape"] for k,v in tensors.items()
                   if k.startswith("embeddings.") or k.startswith("pooler.")}
layer_indices = sorted({int(k.split(".")[2]) for k in tensors if k.startswith("encoder.layer.")})
assert layer_indices == [0, 1, 2, 3]
reading_sources = [
    {**identity(".venv-dense/Lib/site-packages/transformers/models/bert/tokenization_bert_fast.py"),
     "actual_read_lines": [75, 116], "evidence": "d3076f", "scope": "constructor only"},
    {**identity(".venv-dense/Lib/site-packages/transformers/models/bert/tokenization_bert.py"),
     "actual_read_lines": [31, 40], "evidence": "d3076f", "scope": "load_vocab only"}]
for row in prep["tokenizer_files"]:
    current = identity(row["path"])
    assert current["bytes"] == row["bytes"] and current["sha256"] == row["sha256"]
manifest = {"recorded_utc": datetime.now(timezone.utc).isoformat(),
            "runtime": {"resolution": identity("research/application-dense-runtime-resolution.json"),
                        "lock": identity("research/requirements/application-dense-win-cpu.lock.txt"),
                        "installed_packages_matched": len(requested["packages"]),
                        "install_report": identity(".references/application-dense-runtime/install-v1.json"),
                        "install_evidence": "df1aa3", "pip_check_evidence": "690655",
                        "CPU_import_tokenizer_evidence": "1211bc", "virtualenv": ".venv-dense"},
            "tokenizer_files": prep["tokenizer_files"], "bounded_library_reading": reading_sources,
            "weight_acquisition": weights,
            "weight_header_inspection": {"scope": "safetensors JSON header shapes/byte extents, no tensor values or model",
                                         "header_bytes": header_length, "tensor_count": len(tensors),
                                         "elements_by_dtype": elements, "selected_shapes": selected_shapes,
                                         "layer_indices": layer_indices},
            "adopted_tokenizer_probe": identity("research/results/application-dense-tokenizer-v2.json"),
            "tokenizer_probe_evidence": {"first": "d4d2b2", "readback_issue": "d3076f",
                                         "corrected": "c80f42", "encoding_identity_comparison": "c1dbf1"},
            "not_performed": ["model forward", "training", "ANN", "retrieval quality evaluation", "independent review"]}
target = ROOT / "research/manifests/application-dense-runtime.json"
with target.open("xb") as stream:
    stream.write((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
validation = {"status": "bounded_tokenizer_and_runtime_checks_passed",
              "input_freeze_commit": "dac329d", "adopted_revision": 2, "inputs": 17,
              "v1_v2_unchanged_encodings": 17, "position_annotations_compared": 1131,
              "raw_result_identity": identity("research/results/application-dense-tokenizer-v2.json"),
              "script_identity": identity("research/application-dense-tokenizer-probe.py"),
              "v1_source_identity": identity("research/results/application-dense-tokenizer-v1-source.py"),
              "runtime_manifest": identity("research/manifests/application-dense-runtime.json"),
              "notes": identity("research/reading/application-dense-tokenizer-primary.md"),
              "coverage_limit": "wordpiece-continuation example did not produce a ## subword; not counted as that coverage",
              "model_forward_or_training": False, "independent_review": False}
with (ROOT / "research/application-dense-tokenizer-validation.json").open("xb") as stream:
    stream.write((json.dumps(validation, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"packages_verified": len(requested["packages"]), "tensor_count": len(tensors),
                  "elements_by_dtype": elements, "selected_shapes": selected_shapes, "layer_indices": layer_indices,
                  "model_executed": False, "tokenizer_probe_revision": 2}, ensure_ascii=False))
