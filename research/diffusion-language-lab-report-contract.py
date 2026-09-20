"""Author-time schema capture after checks, not a generated experiment result."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
lab = root / "labs/52-diffusion-language"
sys.path.insert(0, str(lab))
from checks import run_checks

target = lab / "report-contract.json"
if target.exists():
    raise FileExistsError(target)
result = run_checks(json.loads((lab / "fixture.json").read_text(encoding="utf-8")))
target.write_text(json.dumps({"schema_version": 1, "configuration": result["configuration"],
                              "check_names": result["checks"]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"checks": len(result["checks"]), "contract": str(target)}, ensure_ascii=False))
