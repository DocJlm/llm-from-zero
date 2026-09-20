"""Run the actual examples from foundation chapters 206-208 in isolated folders.

Git operations are restricted to a fresh, resolved temporary repository. No main
repository branch, index, config or commit is changed. All cleanup targets are
children of the explicitly checked temporary parent.
"""

from pathlib import Path
import builtins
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
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
COURSE = ROOT / "docs/zh-cn/course/02-computer-python"
CHECK_PARENT = (ROOT / "research/reading/foundations-checks").resolve()
CHECKS = []


def blocks(filename, language="python"):
    text = (COURSE / filename).read_text(encoding="utf-8")
    return re.findall(r"```" + language + r"\n(.*?)\n```", text, re.S)


def expect_error(operation, kind, contains=None):
    try:
        operation()
    except kind as error:
        if contains is not None:
            assert contains in str(error), str(error)
        return error
    raise AssertionError("Expected " + kind.__name__)


def run_code(code, filename, namespace=None):
    namespace = namespace if namespace is not None else {}
    namespace.setdefault("__file__", str(filename))
    namespace.setdefault("__name__", "__main__")
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exec(compile(code, str(filename), "exec"), namespace)
    return namespace, output.getvalue()


def process(args, cwd, *, env, input=None, expected=0):
    result = subprocess.run(args, cwd=cwd, env=env, input=input,
                            text=True, encoding="utf-8", capture_output=True, timeout=40)
    assert result.returncode == expected, (args, result.returncode, result.stdout, result.stderr)
    return result


def main():
    debug = blocks("exceptions-and-debugging.md")
    classes = blocks("classes-and-objects.md")
    git_blocks = blocks("git-and-reading-projects.md")
    tools_code = next(b for b in blocks("functions-and-dictionaries.md") if b.startswith("def validate_record("))
    io_code = next(b for b in blocks("text-files-and-json.md") if "def load_records_json(path):" in b)
    records = json.loads(blocks("text-files-and-json.md", "json")[0])
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    CHECK_PARENT.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="debug-class-git-", dir=CHECK_PARENT) as directory:
        sandbox = Path(directory).resolve()
        assert sandbox.is_relative_to(CHECK_PARENT) and sandbox != CHECK_PARENT
        (sandbox / "practice_tools.py").write_text(tools_code + "\n", encoding="utf-8")
        (sandbox / "practice_io.py").write_text(io_code + "\n", encoding="utf-8")
        (sandbox / "practice_book.py").write_text(classes[3] + "\n", encoding="utf-8")
        data = sandbox / "data"
        data.mkdir()
        source = data / "practice.json"
        source.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        sys.path.insert(0, str(sandbox))
        try:
            tools = importlib.import_module("practice_tools")
            book_module = importlib.import_module("practice_book")
            Book = book_module.PracticeBook
            expect_error(lambda: run_code(debug[0], sandbox / "syntax_demo.py"), SyntaxError)
            expect_error(lambda: run_code(debug[1], sandbox / "broken_report.py"), TypeError, "unsupported operand")
            expect_error(lambda: run_code(debug[2], sandbox / "validate_demo.py"), TypeError, "correct")
            _, output = run_code(debug[3], sandbox / "repr_demo.py")
            assert "'8\\n'" in output and "<class 'str'>" in output and output.endswith("8\n")
            for user_input, expected in [("10", "记录题数： 10"), ("0", "题数必须大于 0"), ("三道", "请输入整数")]:
                with patch.object(builtins, "input", return_value=user_input):
                    _, output = run_code(debug[4], sandbox / "input_demo.py")
                    assert expected in output, output
            namespace, output = run_code(debug[5], sandbox / "explain_load.py")
            assert "加载条数： 4" in output
            missing = data / "absent.json"
            error = expect_error(lambda: namespace["load_with_context"](missing), ValueError, str(missing))
            assert isinstance(error.__cause__, FileNotFoundError)
            invalid = data / "invalid.json"
            invalid.write_text("[", encoding="utf-8")
            error = expect_error(lambda: namespace["load_with_context"](invalid), ValueError)
            assert isinstance(error.__cause__, json.JSONDecodeError)
            _, output = run_code(debug[6], sandbox / "finally_demo.py")
            assert output.splitlines() == ["开始检查", "结束本次检查", "没有生成报告： 演示用的坏记录"]
            _, output = run_code(debug[7], sandbox / "check_summary.py")
            assert "四项检查通过" in output
            _, output = run_code(debug[8], sandbox / "step_summary.py")
            assert output.strip() == "0.6"
            _, output = run_code(debug[9], sandbox / "check_bool.py")
            assert "通过：布尔值被拒绝" in output
            CHECKS.append("206: all 10 Python blocks checked, including three intentional failures and three input branches")

            (sandbox / "broken_report.py").write_text(debug[1] + "\n", encoding="utf-8")
            result = process([sys.executable, "broken_report.py"], sandbox, env=env, expected=1)
            assert "in make_report" in result.stderr and "in accuracy" in result.stderr
            assert "unsupported operand type(s) for /: 'str' and 'int'" in result.stderr
            (sandbox / "step_summary.py").write_text(debug[8] + "\n", encoding="utf-8")
            result = process([sys.executable, "-m", "pdb", "step_summary.py"], sandbox, env=env,
                             input="b total_rate\nc\nn\np total_correct\nn\np total_questions\nc\nq\n")
            assert "Breakpoint 1" in result.stdout and "0.6" in result.stdout, result.stdout
            assert result.stdout.count("(Pdb) 0\n") == 2, result.stdout
            assert "NameError" not in result.stdout and "Error" not in result.stdout, result.stdout
            (sandbox / "check_summary.py").write_text(debug[7] + "\n", encoding="utf-8")
            assert "四项检查通过" in process([sys.executable, "check_summary.py"], sandbox, env=env).stdout
            # Formal validation must survive -O; the deliberate string input remains invalid.
            (sandbox / "validate_demo.py").write_text(debug[2] + "\n", encoding="utf-8")
            assert "TypeError" in process([sys.executable, "-O", "validate_demo.py"], sandbox, env=env, expected=1).stderr
            CHECKS.append("206: subprocess traceback frames, documented pdb command sequence, chained causes and -O validation")

            for index in range(8):
                _, output = run_code(classes[index], sandbox / ("class_example_" + str(index) + ".py"))
                if index == 0:
                    assert output.splitlines() == ["小林 1", "小周 0"]
                elif index == 1:
                    assert output.splitlines() == ["1", "1", "True"]
                elif index == 2:
                    assert output.splitlines() == ["9", "True"]
                elif index == 4:
                    assert output.splitlines() == ["小林 4 0.6", "小周 1 0.2", "空记录： None"]
                elif index == 5:
                    assert output.splitlines() == ["8", "['复习循环']", "0 1"]
                elif index == 6:
                    assert output.splitlines() == ["小林 1", "0.8"]
                elif index == 7:
                    assert output.count("已拒绝：") == 3 and output.endswith("剩余条数： 1\n")

            # The exercise supplies an indented method; insert it into the actual class body.
            extension = classes[3] + "\n\n" + classes[8] + "\n"
            extension_ns, _ = run_code(extension, sandbox / "practice_book_extended.py")
            ExtendedBook = extension_ns["PracticeBook"]
            book_module.PracticeBook = ExtendedBook
            try:
                _, output = run_code(classes[9], sandbox / "check_book_find.py")
                assert "查询检查通过" in output
            finally:
                book_module.PracticeBook = Book
            book = Book("小林")
            assert book.summary()["accuracy"] is None
            first = copy.deepcopy(records[0])
            first["notes"] = ["original"]
            book.add(first)
            first["notes"].append("external")
            view = book.snapshot()
            view[0]["notes"].append("snapshot")
            assert book.snapshot()[0]["notes"] == ["original"]
            before = book.snapshot()
            bad_inputs = [None, {"id": "r002"}, dict(records[1], correct=True),
                          dict(records[1], correct=11), dict(records[1], learner="小周"), records[0]]
            for value in bad_inputs:
                try:
                    book.add(value)
                except (TypeError, ValueError):
                    pass
                else:
                    raise AssertionError("Invalid record accepted")
                assert book.snapshot() == before
            for name in [None, 3, True]:
                expect_error(lambda: Book(name), TypeError)
            for name in ["", " \n"]:
                expect_error(lambda: Book(name), ValueError)
            expect_error(lambda: book.summary(1.1), ValueError)
            expect_error(lambda: json.dumps(book), TypeError)
            extended = ExtendedBook("小林")
            extended.add(records[0])
            expect_error(lambda: extended.find(1), TypeError)
            assert extended.find("") is None
            CHECKS.append("207: all 10 blocks checked, including class-body exercise insertion; independence, nested copying, invalid adds, lookup and JSON roundtrip")

        finally:
            sys.path.remove(str(sandbox))
            for name in ["practice_tools", "practice_io", "practice_book"]:
                sys.modules.pop(name, None)

        repository = (sandbox / "git-practice").resolve()
        repository.mkdir()
        assert repository.is_relative_to(sandbox) and repository != ROOT.resolve()
        git_env = {k: v for k, v in env.items() if not k.startswith("GIT_")}
        git_env["GIT_CONFIG_NOSYSTEM"] = "1"
        git_env["GIT_CONFIG_GLOBAL"] = str(sandbox / "empty-gitconfig")
        git_env["GIT_TERMINAL_PROMPT"] = "0"
        (sandbox / "empty-gitconfig").write_text("", encoding="utf-8")
        git_commands = []

        def git(*args):
            git_commands.append(list(args))
            return process(["git", "--no-pager", "-C", str(repository), *args], repository, env=git_env).stdout

        git("init", "-b", "main")
        git("config", "--local", "user.name", "学习者")
        git("config", "--local", "user.email", "learner@example.com")
        # Make fixtures deterministic across line-ending defaults, only in this test repository.
        git("config", "--local", "core.autocrlf", "false")
        git("config", "--local", "core.quotepath", "false")
        assert "No commits yet" in git("status")
        files = {
            ".gitignore": next(b for b in blocks("git-and-reading-projects.md", "text") if b.startswith(".venv/")),
            "README.md": blocks("git-and-reading-projects.md", "markdown")[0],
            "practice_tools.py": tools_code,
            "practice_io.py": io_code,
            "report.py": git_blocks[0],
            "check_report.py": git_blocks[1],
            "data/practice.json": blocks("git-and-reading-projects.md", "json")[0],
        }
        for name, content in files.items():
            path = repository / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content + "\n", encoding="utf-8")
        # Build a real environment and run the exact scripts with its interpreter.
        process([sys.executable, "-m", "venv", "--without-pip", ".venv"], repository, env=env)
        venv_python = repository / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        result = process([str(venv_python), "report.py"], repository, env=env)
        assert result.stdout.splitlines() == ["记录数： 4", "总体答对比例： 0.6"]
        assert "检查通过" in process([str(venv_python), "check_report.py"], repository, env=env).stdout
        assert process([str(venv_python), "-c", "import report; print(report.__name__)"], repository, env=env).stdout == "report\n"
        for relative in ["data/private/example.txt", "runs/example.txt", ".env"]:
            path = repository / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fictional local fixture", encoding="utf-8")
        status = git("status", "--short")
        assert ".venv" not in status and "private" not in status and ".env" not in status
        git("add", *files)
        assert "report.py" in git("diff", "--staged")
        assert len(git("ls-files").splitlines()) == 7
        git("commit", "-m", "加入练习记录统计与检查")
        assert git("status", "--short") == ""
        assert len(git("log", "--oneline", "-3").splitlines()) == 1
        readme = repository / "README.md"
        original_readme = readme.read_text(encoding="utf-8")
        readme.write_text(original_readme + "\n空记录不会当作零分。\n", encoding="utf-8")
        assert "空记录不会当作零分" in git("diff", "--", "README.md")
        git("add", "README.md")
        readme.write_text(readme.read_text(encoding="utf-8") + "\n坏记录会报告错误。\n", encoding="utf-8")
        assert git("status", "--short").strip() == "MM README.md"
        staged = git("diff", "--staged", "--", "README.md")
        assert "+空记录不会当作零分" in staged and "+坏记录会报告错误" not in staged
        assert "+坏记录会报告错误" in git("diff", "--", "README.md")
        git("commit", "-m", "说明空记录处理")
        committed = git("show", "HEAD:README.md")
        assert "空记录不会当作零分" in committed and "坏记录会报告错误" not in committed
        assert "坏记录会报告错误" in readme.read_text(encoding="utf-8")
        git("add", "README.md")
        git("restore", "--staged", "README.md")
        assert git("status", "--short") == " M README.md\n"
        assert git("diff", "--staged") == ""
        assert "坏记录会报告错误" in git("diff", "--", "README.md")
        git("add", "README.md")
        git("commit", "-m", "说明坏记录处理")
        assert git("status", "--short") == ""
        CHECKS.append("208: real isolated Git init/config/add/commit; seven tracked files; MM staging, HEAD contents and restore --staged preserve worktree")

        git("switch", "-c", "percent-display")
        original_report = (repository / "report.py").read_text(encoding="utf-8")
        assert git_blocks[2] in original_report
        percent_report = original_report.replace(git_blocks[2], git_blocks[3])
        (repository / "report.py").write_text(percent_report, encoding="utf-8")
        assert "总体答对百分比： 60.0%" in process([str(venv_python), "report.py"], repository, env=env).stdout
        assert "检查通过" in process([str(venv_python), "check_report.py"], repository, env=env).stdout
        assert "总体答对百分比" in git("diff", "--", "report.py")
        git("add", "report.py")
        git("commit", "-m", "将答对比例显示为百分比")
        git("switch", "main")
        assert (repository / "report.py").read_text(encoding="utf-8") == original_report
        assert "总体答对比例： 0.6" in process([str(venv_python), "report.py"], repository, env=env).stdout
        git("switch", "percent-display")
        assert (repository / "report.py").read_text(encoding="utf-8") == percent_report
        graph = git("log", "--oneline", "--all", "--graph")
        assert "将答对比例显示为百分比" in graph and "加入练习记录统计与检查" in graph
        data_path = repository / "data/practice.json"
        original_data = data_path.read_text(encoding="utf-8")
        data_path.write_text("[]\n", encoding="utf-8")
        assert process([str(venv_python), "report.py"], repository, env=env).stdout.splitlines() == ["记录数： 0", "没有题目可计算比例"]
        data_path.write_text('[{"id":"bad"}]\n', encoding="utf-8")
        assert "缺少字段" in process([str(venv_python), "report.py"], repository, env=env, expected=1).stderr
        data_path.write_text(original_data, encoding="utf-8")
        assert git("diff", "--", "data/practice.json") == ""
        assert git("status", "--short") == ""
        assert len(git("rev-parse", "HEAD").strip()) in [40, 64]
        # Guard fragment: replacing the module name suppresses automatic main().
        guard_output = []
        run_code(git_blocks[4], repository / "guard.py", {"__name__": "report", "main": lambda: guard_output.append(1)})
        assert guard_output == []
        run_code(git_blocks[4], repository / "guard.py", {"__name__": "__main__", "main": lambda: guard_output.append(1)})
        assert guard_output == [1]
        CHECKS.append("208: all 5 Python blocks checked in their documented full-file or replacement context; real venv, entry guard, ratio/percent branches, empty/error inputs")
        CHECKS.append("Git scope: every mutating command used explicit -C pointing at new temporary repo; isolated global/system config; no network, main repo Git mutation or cloud usage")
        result = {
            "date": "2026-09-19",
            "python": sys.version.split()[0],
            "git": process(["git", "--version"], sandbox, env=git_env).stdout.strip(),
            "status": "passed",
            "python_fenced_blocks": {"206": len(debug), "207": len(classes), "208": len(git_blocks)},
            "git_command_count": len(git_commands),
            "checks": CHECKS,
        }
        (ROOT / "research/reading/foundations-debug-class-git-results.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
