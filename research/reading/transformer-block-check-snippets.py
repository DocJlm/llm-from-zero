"""Execute the single explicitly standalone Python example, not method excerpts."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
draft = root / "research/reading/transformer-block-drafts/residual-normalization-ffn.md"
blocks = re.findall(r"```python\n(.*?)\n```", draft.read_text(encoding="utf-8"), re.S)
assert len(blocks) == 1
records = []
for block in blocks:
    result = subprocess.run([sys.executable, "-X", "utf8", "-c", block], capture_output=True, text=True, encoding="utf-8", check=True)
    records.append({"draft": draft.relative_to(root).as_posix(), "code_sha256": hashlib.sha256(block.encode()).hexdigest(),
                    "status": "passed", "stdout": result.stdout.strip()})
(root / "research/reading/transformer-block-snippet-validation.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(records, ensure_ascii=False))
