"""Record verified weight acquisition/header and bounded tokenizer evidence, not inference."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-rerank-sources/bge-reranker-base"


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


acquisition = read("research/application-rerank-weights-acquisition.json")
assert acquisition["status"] == "downloaded_sha_verified_not_loaded"
weights = BASE / "model.safetensors"
assert weights.stat().st_size == acquisition["bytes"]
with weights.open("rb") as stream:
    header_size = struct.unpack("<Q", stream.read(8))[0]
    assert 0 < header_size < 2 * 1024 * 1024
    header_raw = stream.read(header_size)
header = json.loads(header_raw)
tensors = {key: row for key, row in header.items() if key != "__metadata__"}
bytes_per = {"F32": 4, "F16": 2, "BF16": 2, "I64": 8}
elements = Counter()
spans = []
for name, row in tensors.items():
    size = math.prod(row["shape"])
    start, end = row["data_offsets"]
    assert end - start == size * bytes_per[row["dtype"]]
    elements[row["dtype"]] += size
    spans.append((start, end))
spans.sort()
assert spans[0][0] == 0
assert all(previous[1] == current[0] for previous, current in zip(spans, spans[1:]))
assert 8 + header_size + spans[-1][1] == weights.stat().st_size
selected = {key: row for key, row in tensors.items() if key in [
    "roberta.embeddings.word_embeddings.weight", "roberta.embeddings.position_embeddings.weight",
    "roberta.embeddings.position_ids", "classifier.dense.weight", "classifier.out_proj.weight", "classifier.out_proj.bias"]}
assert selected["classifier.out_proj.weight"]["shape"] == [1, 768]
assert selected["roberta.embeddings.word_embeddings.weight"]["shape"] == [250002, 768]
header_report = {"header_bytes": header_size, "header_sha256": hashlib.sha256(header_raw).hexdigest(),
                 "tensor_count": len(tensors), "elements_by_dtype": dict(elements), "selected_tensors": selected,
                 "scope": "Header names/shapes/types/byte ranges only, no tensor values loaded."}
with (ROOT / "research/application-rerank-weight-header.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(header_report, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
validation = read("research/application-rerank-probe-validation.json")
token = read("research/results/application-rerank-tokenizer-v2.json")
runtime = {
    "date": "2026-10-06", "status": "fixed_weights_prepared_tokenizer_checked_model_not_loaded",
    "model_id": "BAAI/bge-reranker-base", "revision": acquisition["revision"],
    "weights": {"path": acquisition["path"], "bytes": acquisition["bytes"], "sha256": acquisition["sha256"],
                "sha_scope": "Hash verified during completed acquisition, size and header rechecked here; no second whole-file hash."},
    "weight_acquisition": identity("research/application-rerank-weights-acquisition.json"),
    "weight_header": identity("research/application-rerank-weight-header.json"),
    "tokenizer_versions": token["versions"], "model_loading": False, "model_forward": False, "training": False,
    "probe_inputs_commit": "77130b1", "tokenizer_cases": validation["case_count"],
    "token_annotations_checked": validation["token_annotations_checked"], "batch_difference": validation["batch_difference"],
    "runtime_source_reading": validation["new_source_reading"],
    "tokenizer_config_scope": "Backend normalizer/template/metaspace/unigram summary and used token rows only, not all250002vocabulary entries or precompiled mapping.",
    "records": [identity(name) for name in [
        "research/application-rerank-probe-validation.json", "research/reading/application-rerank-tokenizer-notes.md",
        "research/results/application-rerank-hand-v1.json", "research/results/application-rerank-tokenizer-v1-failure.json",
        "research/results/application-rerank-tokenizer-v2.json", "research/reading/application-rerank-lab-design.md",
    ]],
    "remaining": ["complete Lab90 input freeze", "actual model loading/key checks", "limited CPU inference and results",
                  "chapter4-8/six exercises and full review/site acceptance"]
}
with (ROOT / "research/manifests/application-rerank-runtime.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(runtime, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(json.dumps(header_report, ensure_ascii=False, indent=2))
