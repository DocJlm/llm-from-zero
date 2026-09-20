"""Local pure-function checks of two defects in the pinned teaching text.

Never starts Flask, calls an API, reads credentials, or attempts a real login.
"""

import ast
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = root / ".references/datawhalechina/easy-vibe/docs/zh-cn/appendix/4-server-and-backend/auth-authorization.md"
blocks = re.findall(r"```python\n(.*?)```", source.read_text(encoding="utf-8"), re.S)
rate_block = next(block for block in blocks if "def get_login_attempts" in block)
tree = ast.parse(rate_block)
names = {"get_login_attempts", "check_rate_limit", "record_login_attempt"}
nodes = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
         or isinstance(node, ast.FunctionDef) and node.name in names]
for node in nodes:
    if isinstance(node, ast.Import):
        assert all(item.name == "time" for item in node.names)
    if isinstance(node, ast.ImportFrom):
        assert node.module == "functools"
namespace = {}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), namespace)
allowed = []
for _ in range(20):
    namespace["record_login_attempt"]("synthetic-user")
    allowed.append(namespace["check_rate_limit"]("synthetic-user"))
state = namespace["get_login_attempts"]("synthetic-user")
assert all(allowed) and state == (0, 0)

csrf_block = next(block for block in blocks if 'def transfer()' in block)
csrf_function = next(node for node in ast.parse(csrf_block).body if isinstance(node, ast.FunctionDef))
check = next(node.test for node in csrf_function.body if isinstance(node, ast.If))
condition = compile(ast.Expression(check), str(source), "eval")
missing_rejected = eval(condition, {"token": None, "session": {}})
assert missing_rejected is False

result = {
    "source_commit": "130e9b75b28b524e8cc74e615fd9733a4e2b330d",
    "scope": "Extracted local standard-library functions and one condition only; no server or network.",
    "after_20_synthetic_failures": {"cached_state": state, "all_checks_allowed": all(allowed)},
    "csrf_missing_header_and_session_rejected": missing_rejected,
    "meaning": "These observations confirm defects in upstream examples, not a successful authentication implementation.",
}
(root / "research/reading/easy-vibe-auth-example-check.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(result, ensure_ascii=False))
