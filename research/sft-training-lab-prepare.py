"""Copy approved immutable data/vocabulary and adapt config metadata only."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/54-small-sft"
DESIGN = ROOT / "research/reading"
freeze_path = DESIGN / "sft-training-design-freeze.json"
assert hashlib.sha256(freeze_path.read_bytes()).hexdigest() == "627429e95c63271e851a799c1a41c439f9ba529f2d3fd79dcd75ddfacc08b47b"
freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
for item in freeze["artifacts"] + freeze["inherited_sources"]:
    assert hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() == item["sha256"], item["path"]

def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw
    else:
        path.write_bytes(raw)

write(LAB / "data/dialogues.json", (DESIGN / "sft-training-design-data.json").read_bytes())
write(LAB / "vocabulary.json", (DESIGN / "sft-training-design-vocabulary.json").read_bytes())
config = json.loads((DESIGN / "sft-training-design-config.json").read_text(encoding="utf-8"))
config["schema"] = "lab54-config-v1"
config["status"] = "approved_fixed_training_config"
config["design_freeze_sha256"] = hashlib.sha256(freeze_path.read_bytes()).hexdigest()
config["data"]["candidate_path"] = "labs/54-small-sft/data/dialogues.json"
write(LAB / "config.json", (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode())
write(LAB / "requirements.txt", (ROOT / "labs/30-first-lm-training/requirements.txt").read_bytes())
print("Approved fixed data/vocab/config materialized; no training")
