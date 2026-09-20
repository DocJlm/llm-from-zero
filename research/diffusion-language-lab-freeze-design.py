from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
paths = ["research/reading/diffusion-language-design-contract.md",
         "research/reading/diffusion-language-design-fixture.json",
         "research/reading/diffusion-language-design-sources.json",
         "research/diffusion-language-design-materialize.py"]
target = root / "research/reading/diffusion-language-design-freeze.json"
if target.exists():
    raise FileExistsError(target)
entries = []
for name in paths:
    data = (root / name).read_bytes()
    entries.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
target.write_text(json.dumps({"status": "root_approved_before_implementation", "files": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lab = root / "labs/52-diffusion-language"
lab.mkdir(parents=True, exist_ok=True)
fixture_target = lab / "fixture.json"
if fixture_target.exists():
    raise FileExistsError(fixture_target)
fixture_target.write_bytes((root / paths[1]).read_bytes())
print("Design identities frozen; unchanged fixture copied to Lab52.")
