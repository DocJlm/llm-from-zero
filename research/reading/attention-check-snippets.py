"""Execute each self-contained authored Python block, no shell or upstream code."""
import contextlib
import hashlib
import io
import json
import re
from pathlib import Path

results = []
for name in ["sequence-models", "causal-attention"]:
    path = Path(f"docs/zh-cn/course/06-transformer/{name}.md")
    for number, code in enumerate(re.findall(r"```python\n(.*?)```", path.read_text(encoding="utf-8"), re.S), 1):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exec(compile(code, str(path) + f":block{number}", "exec"), {"__name__": "__main__"})
        results.append({"path": str(path), "block": number,
                        "sha256": hashlib.sha256(code.encode()).hexdigest(), "status": "passed",
                        "actual_stdout": stdout.getvalue()})
Path("research/reading/attention-snippet-validation.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(results, ensure_ascii=False, indent=2))
