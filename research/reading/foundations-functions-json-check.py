"""Check the actual teaching code extracted from the two foundation chapters.

Run from the repository root. All temporary file writes stay in a checked
temporary directory under research/reading/foundations-checks.
"""

from pathlib import Path
import contextlib
import copy
import importlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
COURSE = ROOT / "docs/zh-cn/course/02-computer-python"
FUNCTIONS_PAGE = COURSE / "functions-and-dictionaries.md"
FILES_PAGE = COURSE / "text-files-and-json.md"


def blocks(page, language="python"):
    return re.findall(r"```" + language + r"\n(.*?)\n```", page.read_text(encoding="utf-8"), re.S)


def expect_error(operation, error_class, contains=None):
    try:
        operation()
    except error_class as error:
        if contains is not None:
            assert contains in str(error), str(error)
    else:
        raise AssertionError("Expected " + str(error_class))


def main():
    function_blocks = blocks(FUNCTIONS_PAGE)
    file_blocks = blocks(FILES_PAGE)
    tools_code = next(block for block in function_blocks if block.startswith("def validate_record("))
    io_code = next(block for block in file_blocks if "def load_records_json(path):" in block)
    app_code = next(block for block in file_blocks if "raise SystemExit(" in block)
    input_records = json.loads(blocks(FILES_PAGE, "json")[0])
    checks = []
    temporary_parent = (ROOT / "research/reading/foundations-checks").resolve()
    temporary_parent.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="functions-json-", dir=temporary_parent) as directory:
        sandbox = Path(directory).resolve()
        assert sandbox.is_relative_to(temporary_parent)
        (sandbox / "practice_tools.py").write_text(tools_code + "\n", encoding="utf-8")
        (sandbox / "practice_io.py").write_text(io_code + "\n", encoding="utf-8")
        (sandbox / "practice_files.py").write_text(app_code + "\n", encoding="utf-8")
        data = sandbox / "data"
        data.mkdir()
        source = data / "practice.json"
        source.write_text(json.dumps(input_records, ensure_ascii=False), encoding="utf-8")
        sys.path.insert(0, str(sandbox))
        try:
            tools = importlib.import_module("practice_tools")
            file_tools = importlib.import_module("practice_io")
            for page_name, code_blocks in [("functions", function_blocks), ("files", file_blocks)]:
                for index, block in enumerate(code_blocks):
                    namespace = {"__file__": str(sandbox / (page_name + "-example-" + str(index) + ".py"))}
                    with contextlib.redirect_stdout(io.StringIO()):
                        exec(compile(block, str(namespace["__file__"]), "exec"), namespace)
            checks.append("Executed every Python block: functions=" + str(len(function_blocks)) + ", files=" + str(len(file_blocks)))

            original = copy.deepcopy(input_records)
            result = tools.summarize(input_records)
            assert result == {"record_count": 4, "total_correct": 24, "total_questions": 40, "met_count": 2, "accuracy": 0.6}
            assert input_records == original
            empty = tools.summarize([])
            assert empty["accuracy"] is None and empty["record_count"] == 0
            mixed = [copy.deepcopy(input_records[0]), {"id": "r005", "learner": "小林", "question_count": 5, "correct": 1}]
            assert tools.summarize(mixed)["accuracy"] == 0.6
            assert tools.summarize(mixed)["met_count"] == 1
            assert tools.summarize(mixed, target_rate=0.9)["met_count"] == 0
            zeros = [dict(input_records[0], correct=0)]
            assert tools.summarize(zeros)["accuracy"] == 0.0
            checks.append("Original, empty, zero-score, unequal-question-count, threshold and non-mutation cases")

            good = input_records[0]
            for field in ["id", "learner", "question_count", "correct"]:
                invalid = dict(good)
                invalid.pop(field)
                expect_error(lambda: tools.summarize([invalid]), ValueError, "缺少字段：" + field)
            for field in ["id", "learner"]:
                for bad in ["", "   ", 8, None, False]:
                    expect_error(lambda: tools.summarize([dict(good, **{field: bad})]), ValueError)
            for field in ["question_count", "correct"]:
                for bad in ["8", True, 8.0, None]:
                    expect_error(lambda: tools.summarize([dict(good, **{field: bad})]), ValueError)
            for override in [{"question_count": 0}, {"question_count": -1}, {"correct": -1}, {"correct": 11}]:
                expect_error(lambda: tools.summarize([dict(good, **override)]), ValueError)
            expect_error(lambda: tools.summarize([good, dict(good)]), ValueError, "编号重复")
            expect_error(lambda: tools.summarize({"record": good}), TypeError)
            expect_error(lambda: tools.summarize([None]), ValueError, "第 1 条记录")
            for bad in [True, "0.8", None]:
                expect_error(lambda: tools.summarize([], bad), TypeError)
            for bad in [-0.1, 1.1, float("nan"), float("inf")]:
                expect_error(lambda: tools.summarize([], bad), ValueError)
            checks.append("Required fields, integer/bool distinction, ranges, duplicate ids and target validation")

            special = [dict(good, note='第一行\n第二行，含 "引号" 和 🧠')]
            json_path = data / "roundtrip.json"
            jsonl_path = data / "roundtrip.jsonl"
            file_tools.save_records_json(json_path, special)
            file_tools.save_records_jsonl(jsonl_path, special)
            assert file_tools.load_records_json(json_path) == special
            assert file_tools.load_records_jsonl(jsonl_path) == special
            assert len(jsonl_path.read_text(encoding="utf-8").splitlines()) == 1
            assert not jsonl_path.read_bytes().startswith(b"\xef\xbb\xbf")
            file_tools.save_records_json(json_path, [])
            file_tools.save_records_jsonl(jsonl_path, [])
            assert file_tools.load_records_json(json_path) == []
            assert file_tools.load_records_jsonl(jsonl_path) == []
            checks.append("JSON/JSONL Unicode, embedded newline and empty-list round trips")

            sentinel = data / "existing-output.txt"
            for save in [file_tools.save_records_json, file_tools.save_records_jsonl]:
                for invalid in [[dict(good, correct="8")], [dict(good, extra=Path("a"))], [dict(good, extra=float("nan"))]]:
                    sentinel.write_bytes(b"KEEP-EXISTING-DATA")
                    expect_error(lambda: save(sentinel, invalid), (TypeError, ValueError))
                    assert sentinel.read_bytes() == b"KEEP-EXISTING-DATA"
            checks.append("Validation/serialization failures preserve existing output before opening it")

            bad_json = data / "bad.json"
            for text in ["", '{"x":}', '[{"id":"r1",}]']:
                bad_json.write_text(text, encoding="utf-8")
                expect_error(lambda: file_tools.load_records_json(bad_json), ValueError)
            bad_json.write_text(json.dumps(good), encoding="utf-8")
            expect_error(lambda: file_tools.load_records_json(bad_json), TypeError, "必须是列表")
            bad_json.write_bytes(b"\xff")
            expect_error(lambda: file_tools.load_records_json(bad_json), UnicodeDecodeError)
            expect_error(lambda: file_tools.load_records_json(data / "missing.json"), FileNotFoundError)
            checks.append("Missing file, invalid UTF-8, JSON syntax and wrong top-level structure")

            first_line = json.dumps(good, ensure_ascii=False)
            bad_jsonl = data / "bad.jsonl"
            for second in ["  ", '{"bad":}', json.dumps(dict(good, correct=True)), json.dumps({"id": "r002"})]:
                bad_jsonl.write_text(first_line + "\n" + second + "\n", encoding="utf-8")
                expect_error(lambda: file_tools.load_records_jsonl(bad_jsonl), ValueError, "第 2 行")
            bad_jsonl.write_text(first_line + "\n" + first_line + "\n", encoding="utf-8")
            expect_error(lambda: file_tools.load_records_jsonl(bad_jsonl), ValueError, "已在第 1 行出现")
            checks.append("JSONL blank/syntax/schema errors and duplicate ids report the correct physical lines")

            elsewhere = sandbox / "another-directory"
            elsewhere.mkdir()
            run_env = dict(os.environ, PYTHONIOENCODING="utf-8")
            completed = subprocess.run([sys.executable, str(sandbox / "practice_files.py")], cwd=elsewhere, env=run_env, text=True, encoding="utf-8", capture_output=True)
            assert completed.returncode == 0, completed.stderr
            assert "总体答对比例： 0.6" in completed.stdout
            assert "JSON 副本一致： True" in completed.stdout
            assert "JSONL 副本一致： True" in completed.stdout
            source.write_text("[]", encoding="utf-8")
            completed = subprocess.run([sys.executable, str(sandbox / "practice_files.py")], cwd=elsewhere, env=run_env, text=True, encoding="utf-8", capture_output=True)
            assert completed.returncode == 0, completed.stderr
            assert json.loads((data / "report.json").read_text(encoding="utf-8"))["accuracy"] is None
            source.write_text('[{"id":"r001"}]', encoding="utf-8")
            completed = subprocess.run([sys.executable, str(sandbox / "practice_files.py")], cwd=elsewhere, env=run_env, text=True, encoding="utf-8", capture_output=True)
            assert completed.returncode != 0 and "缺少字段" in completed.stderr
            checks.append("Complete application from another cwd; empty input writes null; invalid input exits nonzero")
        finally:
            sys.path.remove(str(sandbox))
            sys.modules.pop("practice_tools", None)
            sys.modules.pop("practice_io", None)

    report = {"python": sys.version.split()[0], "checks": checks, "status": "passed"}
    destination = ROOT / "research/reading/foundations-functions-json-results.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
