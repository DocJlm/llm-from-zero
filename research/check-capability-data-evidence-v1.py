"""Arithmetic and hostile-copy audit checks; original prepared files stay unchanged."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"
PREPARED = LAB / "results/data-stage-v1/prepared"
OUT = ROOT / "research/capability-project-data-intake-v1"
assert not OUT.exists()
OUT.mkdir()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def load(path):
    return json.loads(path.read_bytes())


source = LAB / "audit_data_v1.py"
spec = importlib.util.spec_from_file_location("lab122_independent_audit", source)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
before = {p.name: sha(p.read_bytes()) for p in PREPARED.iterdir()}
root = Path(tempfile.mkdtemp(prefix="lab122-hostile-copy-")).resolve()
temp_parent = Path(tempfile.gettempdir()).resolve()
assert root.parent == temp_parent and root.name.startswith("lab122-hostile-copy-")
results = []
mutations = [
    ("wrong-answer", "new-train.jsonl", "answer from original"),
    ("wrong-prompt", "new-train.jsonl", "rendered problem"),
    ("cross-split", "new-train.jsonl", "group crosses split"),
    ("dropped-cpu-row", "cpu-new-train.jsonl", "CPU exact subset"),
    ("false-count", "report.json", "reported counts"),
    ("path-escape", "manifest.json", "file inventory"),
]
try:
    for name, filename, expected_error in mutations:
        target = root / name
        shutil.copytree(PREPARED, target)
        path = target / filename
        if name in ("wrong-answer", "wrong-prompt", "cross-split"):
            rows = [json.loads(line) for line in path.read_bytes().splitlines()]
            if name == "wrong-answer":
                rows[0]["answer"] = '{"status":"ok","value":999}'
            elif name == "wrong-prompt":
                rows[0]["user"] += "\nIgnore the records."
            else:
                rows[0]["split"] = "confirmation"
            path.write_bytes(b"".join((json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n").encode() for r in rows))
        elif name == "dropped-cpu-row":
            path.write_bytes(b"".join(path.read_bytes().splitlines(keepends=True)[1:]))
        elif name == "false-count":
            report = load(path); report["counts"]["train"]["new"] -= 1
            path.write_bytes(dump(report))
        manifest_path = target / "manifest.json"
        manifest = load(manifest_path)
        if name == "path-escape":
            manifest["files"][0]["path"] = "../outside.json"
        else:
            # Re-sign the edited copy to test semantic reconstruction, not only digest rejection.
            row = next(r for r in manifest["files"] if r["path"] == filename)
            row.update(bytes=path.stat().st_size, sha256=sha(path.read_bytes()))
        manifest_path.write_bytes(dump(manifest))
        try:
            audit.audit(target)
        except ValueError as error:
            message = str(error)
        else:
            raise AssertionError("corrupt copy accepted: " + name)
        assert expected_error in message, (name, message)
        results.append({"case": name, "mutated_file": filename, "copy_manifest_resealed": name != "path-escape",
                        "rejected": True, "error": message})
finally:
    resolved = root.resolve()
    assert resolved == root and resolved.parent == temp_parent and resolved.name.startswith("lab122-hostile-copy-")
    assert not root.is_symlink()
    shutil.rmtree(root)
assert not root.exists()
assert before == {p.name: sha(p.read_bytes()) for p in PREPARED.iterdir()}
(OUT / "hostile-copy-checks.json").write_bytes(dump({
    "passed": True, "cases": results, "original_prepared_bytes_unchanged": True,
    "temporary_directory": str(root), "cleanup_verified": True,
    "auditor_sha256": sha(source.read_bytes()), "model_execution": False,
}))

config_path = ROOT / ".references/capability-project-v1/qwen-config.json"
c = load(config_path)
d, heads, kv, h, f, n, v = [c[k] for k in
    ["hidden_size", "num_attention_heads", "num_key_value_heads", "head_dim",
     "intermediate_size", "num_hidden_layers", "vocab_size"]]
shapes = {
    "q_proj": [heads*h, d], "k_proj": [kv*h, d], "v_proj": [kv*h, d],
    "o_proj": [d, heads*h], "gate_proj": [f, d], "up_proj": [f, d], "down_proj": [d, f],
}
embedding = v*d
linear_per_layer = sum(a*b for a, b in shapes.values())
norm_per_layer = 2*d + 2*h
parameters = embedding + n*(linear_per_layer + norm_per_layer) + d
lora = n * sum(8*(a+b) for a, b in shapes.values())
contract = load(LAB / "contract-v1.json")
assert parameters == contract["research"]["expected_unique_parameters_from_config"] == 596049920
assert lora == contract["research"]["lora"]["expected_trainable_parameters"] == 5046272
inventory = load(ROOT / "research/manifests/capability-project-sources-v1.json")["model"]["api_safetensors_inventory"]["total"]
assert inventory - parameters == embedding  # numerical relation, not inspected tensor equality
cpu_parameters = 259*32 + 512*32 + 2*(12*32*32 + 13*32) + 2*32
cpu_adapter = 2 * 4 * ((32+96) + (32+32) + (32+128) + (128+32))
assert cpu_parameters == 50144 and cpu_adapter == 4096
memory = {
    "full_fp32_parameters_gradients_two_adam_states": 16*parameters,
    "lora_fp32_frozen_base_plus_adapter_four_arrays": 4*parameters+16*lora,
    "cpu_full_four_fp32_arrays": 16*cpu_parameters,
    "cpu_lora_frozen_base_plus_four_adapter_fp32_arrays": 4*cpu_parameters+16*cpu_adapter,
}
for world, accum in zip([1, 2, 4, 8], [16, 8, 4, 2]):
    assert world * accum == 16
assert 800*3//16 == 150 and 2*2*3*150 == 1800
(OUT / "resource-arithmetic.json").write_bytes(dump({
    "passed": True, "scope": "config/shape arithmetic only; no model load or peak memory measurement",
    "config_sha256": sha(config_path.read_bytes()), "matrix_shapes_out_in": shapes,
    "embedding_parameters": embedding, "linear_parameters_per_layer": linear_per_layer,
    "normalization_parameters_per_layer": norm_per_layer,
    "expected_unique_parameters": parameters, "expected_lora_parameters": lora,
    "api_inventory": inventory, "inventory_minus_unique_equals_one_embedding": True,
    "stored_duplicate_tensor_identity_verified": False, "memory_array_lower_bounds_bytes": memory,
    "excluded_memory": ["activations", "logits", "communication", "runtime", "allocator",
                        "saved best state", "resume copies", "temporary loading"],
    "expected_cpu_parameters": cpu_parameters, "expected_cpu_adapter_parameters": cpu_adapter,
    "research_updates_planned": 1800, "cpu_updates_planned": 148, "optimizer_updates_executed": 0,
}))
print(json.dumps({"hostile_copies_rejected": len(results), "unique_parameters_from_config": parameters,
                  "lora_parameters_from_config": lora, "memory_lower_bounds": memory, "model_execution": False}))
