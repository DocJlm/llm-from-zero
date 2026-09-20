"""Freeze the completed bounded Lab49 repair without changing historical records."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"
LAB = ROOT / "labs/49-moe-mtp"
freeze_path = READING / "moe-mtp-repair-freeze.json"
assert not freeze_path.exists()
archive = json.loads((READING / "moe-mtp-repair-before/manifest.json").read_text(encoding="utf8"))
validation = json.loads((READING / "moe-mtp-repair-validation-v1/validation.json").read_text(encoding="utf8"))

def entry(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}

for old in archive["files"]:
    assert entry(ROOT / old["archive"])["sha256"] == old["sha256"]
for checked in validation["source_before_after"]:
    current = entry(ROOT / checked["path"])
    expected = ("f400d13c5435612f59a9843edbe1b1e4e0d01eefb1d4731881fef42a271c366c"
                if current["path"].endswith("/README.md") else checked["after_sha256"])
    assert current["sha256"] == expected, current["path"]
old_freeze = READING / "moe-mtp-lab-freeze.json"
assert entry(old_freeze)["sha256"] == archive["original_freeze_sha256"]
original = json.loads(old_freeze.read_text(encoding="utf8"))
changed = {"labs/49-moe-mtp/" + name for name in ("run.py", "check_examples.py", "verify_saved.py", "README.md")}
for old in original["files"]:
    if old["path"] not in changed:
        assert entry(ROOT / old["path"])["sha256"] == old["sha256"], old["path"]
v2 = LAB / "runs/cpu-fixed-v2/report.json"
assert entry(v2)["sha256"] == validation["formal_v2_sha256"]
report = json.loads(v2.read_text(encoding="utf8"))
for name, sha in report["sources"].items():
    assert entry(LAB / name)["sha256"] == sha, name
paths = [ROOT / old["path"] for old in archive["files"]]
paths += [v2, LAB / "runs/cpu-fixed-v1/report.json", old_freeze]
paths += sorted(p for p in READING.glob("moe-mtp-repair-*") if p.is_file())
paths += sorted(p for p in (READING / "moe-mtp-repair-before").rglob("*") if p.is_file())
paths += sorted(p for p in (READING / "moe-mtp-repair-validation-v1").rglob("*") if p.is_file())
paths += sorted(p for p in (ROOT / "research").glob("moe-mtp-repair-*.py") if p.is_file())
paths = sorted(set(paths))
result = {"status": "frozen", "scope": "Authorized Lab49 alpha repair, original sources and report retained; no site/publication claim",
          "formal_v2_sha256": entry(v2)["sha256"], "original19_except_authorized4_preserved": True,
          "validation_readme_sha_is_intermediate": True,
          "readme_only_after_validation": "program map 32 -> 34 and name the two alpha regressions; no source-identity or numerical change",
          "files": [entry(p) for p in paths]}
with freeze_path.open("x", encoding="utf8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write("\n")
print(json.dumps({"files": len(paths), "freeze": entry(freeze_path), "formal_v2_sha256": result["formal_v2_sha256"]}, indent=2))
