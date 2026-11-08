"""Check selected control-flow functions from the pinned AIMO submission on synthetic strings."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from functools import cache
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".references/numina-aimo-20261108/kaggle-solution.ipynb"
manifest = json.loads((ROOT / "research/manifests/numina-aimo-20261108.json").read_bytes())
expected = next(row["sha256"] for row in manifest["sources"] if row["path"] == SOURCE.name)
data = SOURCE.read_bytes()
assert sha256(data).hexdigest() == expected
cells = json.loads(data)["cells"]
functions = {
    12: {"execute_completion"},
    14: {"extract_boxed_answer", "normalize_answer"},
    16: {"process_code"},
    18: {"filter_answers", "get_majority_vote"},
}
env = {"re": re, "Counter": Counter}
for index, names in functions.items():
    module = ast.parse("".join(cells[index]["source"]))
    module.body = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in module.body} == names
    exec(compile(module, f"pinned-cell-{index}", "exec"), env)

observations = []
def check(label, actual, expected_result):
    assert actual == expected_result, (label, actual, expected_result)
    observations.append({"case": label, "result": actual})

def trace(text, restart=True, last=False):
    row = {"gen_texts": text, "text": "PROMPT", "model_answers": "-1", "should_prune": False, "has_code": True}
    with redirect_stdout(StringIO()):
        return env["process_code"](row, restart, last)

check("tenths beyond the declared tolerance survive rounding", env["filter_answers"](["2.49", "2.51"]), [2, 3])
check("ties to even, negative rounded zero, and integer residues", env["filter_answers"](["2.5", "3.5", "-0.4", "-2", "1007", "7"]), [2, 4, 0, 7, 7])
check("fractions and non-finite outputs are dropped", env["filter_answers"](["1/2", "inf", "nan", ""]), [])
for values, winner in [([], 0), ([3, 7], 3), ([7, 3], 7), ([9, 9, 2, 2, 3], 9)]:
    check(f"vote for {values}", env["get_majority_vote"](values), winner)
check("boxed parser preserves nested grouping", env["extract_boxed_answer"](r"\boxed{\frac{1}{2}}"), r"\frac{1}{2}")
check("fbox alone does not survive the removal step", env["extract_boxed_answer"](r"\fbox{8}"), None)
check("comma normalization", env["normalize_answer"]("1,234"), "1234")
check("boxed answer without any code restarts", trace(r"\boxed{7}")["gen_texts"], "PROMPT")
check("missing code prunes with restart disabled", trace("no code", restart=False)["should_prune"], True)
code = chr(96) * 3 + "python\n1+2\n" + chr(96) * 3
output = chr(96) * 3 + "output\n"
check("answer after code with no recorded output prunes", trace(code + r" \boxed{3}")["should_prune"], True)
finished = trace(code + "\n" + output + "3\n" + chr(96) * 3 + r" \boxed{3}")
check("recognized answer remains eligible for next generation", [finished["model_answers"], finished["should_prune"]], ["3", False])
check("last turn leaves newly generated code without another call", trace(code + "\n" + output, last=True)["model_answers"], "-1")

calls = []
def fake_executor(source):
    calls.append(source.strip())
    return True, "synthetic output"

marker_code = chr(96) * 3 + "python\n# subprocess marker\n" + chr(96) * 3
result = env["execute_completion"](fake_executor, marker_code, True, True)
check("inert marker reaches the fake executor", calls, ["# subprocess marker"])
check("fake execution result wins over preliminary marker rejection", list(result), ["synthetic output", True])
check("candidate-turn upper bound", 48 * 4, 192)
check("new-token ceiling before stops or pruning", 48 * 4 * 2048, 393216)

@cache
def pair_count(remaining):
    """Pair the smallest unused integer once, then solve the smaller instance."""
    if not remaining:
        return 1
    first, *others = remaining
    return sum(
        pair_count(tuple(x for x in others if x != partner))
        for partner in others if partner >= 2 * first
    )

check("independent count for the SC-TIR figure", pair_count(tuple(range(1, 15))), 144)
check("ToRA figure sum roots satisfy the eliminated cubic", [x**3 - 21*x + 20 for x in (-5, 1, 4)], [0, 0, 0])
record = {
    "notebook_sha256": expected, "cells_read": len(cells), "cells_with_functions_checked": list(functions),
    "scope": "Pinned reviewed function definitions only and original synthetic inputs. No generated program, notebook entry point, model, training or GPU was executed.",
    "observations": observations,
}
Path(__file__).with_name("numina-aimo-20261108-checks.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print(f"{len(observations)} bounded checks passed.")
