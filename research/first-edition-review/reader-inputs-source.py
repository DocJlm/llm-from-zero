"""Connect the lesson's literal JSON expressions and ZIP download to their input evidence."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read

COURSE = ROOT / "docs/zh-cn/course/02-computer-python"


def check():
    page = COURSE / "text-files-and-json.md"
    section = page.read_text("utf8").split("{#missing-answer}", 1)[1].split("\n## ", 1)[0]
    expressions = re.findall(r"`((?:json\.loads\(.*?\) is None|len\(json\.loads\(.*?\)\)))`", section)
    assert len(expressions) == 3
    code = "import json\n" + "\n".join(f"print({expr})" for expr in expressions)
    outputs = subprocess.check_output([sys.executable, "-I", "-S", "-c", code], text=True).splitlines()
    assert outputs == ["True", "False", "4"]
    qa_script = HERE.parent / "reading/leedl-qa-labels-20261210.py"
    qa = runpy.run_path(str(qa_script))["check"]()
    assert qa == read(qa_script.with_suffix(".json"))
    for amount in (qa["train_spans"]["inclusive_match"], qa["prediction_rows"], *qa["test_placeholders"].values()):
        assert f"{amount:,}" in section
    assert "今天下雨"[2:3] == "下" and "起点和终点都是 2" in section

    pack = ROOT / "docs/public/labs/notebook-state/notebook-state.zip"
    chapter = COURSE / "notebooks-and-scripts.md"
    target = "/labs/notebook-state/notebook-state.zip"
    assert "](" + target + ")" in chapter.read_text("utf8")
    receipt = read(HERE / "notebook-state-pack.json")
    assert digest(pack) == receipt["sha256"] and len(receipt["members"]) == 16
    rebuilt = runpy.run_path(str(HERE / "notebook-state-pack.py"))
    assert sha256(rebuilt["encode"](rebuilt["contents"]())).hexdigest() == receipt["sha256"]
    runs = receipt["replay"]["kernels"]
    assert [r["cwd"] for r in runs] == [".", "labs/06-notebook-state"]
    assert all(r["matched_saved_outputs"] == 10 for r in runs)
    return dict(expressions=expressions, outputs=outputs, example_character="下", source_commit=qa["commit"],
                test_questions=qa["prediction_rows"], labels=qa["test_placeholders"], usable=qa["usable_test_references"],
                pack=receipt["sha256"], bytes=receipt["bytes"], root=target, members=len(receipt["members"]),
                kernels=[r["cwd"] for r in runs], chapters={p.name:digest(p) for p in [page,chapter]})


if __name__ == "__main__":
    assert __debug__
    print(json.dumps(check(), ensure_ascii=False, indent=2))
