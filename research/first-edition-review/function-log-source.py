"""Run the new lesson listings and compare the two output channels in fresh processes."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, digest, write

COURSE = ROOT / "docs/zh-cn/course/02-computer-python"
FUNCTIONS = COURSE / "functions-and-dictionaries.md"
DEBUG = COURSE / "exceptions-and-debugging.md"


def listings(path):
    return re.findall(r"^`{3}python\n(.*?)\n`{3}$", path.read_text("utf8"), re.M | re.S)


def replace_once(body, before, after):
    assert body.count(before) == 1
    return body.replace(before, after, 1)


def execute(path):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", path.name], cwd=path.parent,
                          capture_output=True, encoding="utf8", timeout=30)


def check():
    functions = listings(FUNCTIONS)
    [pure] = [s for s in functions if "print(remaining_questions.__doc__)" in s]
    [helper] = [s for s in functions if s.startswith("def validate_record(")]
    [logger] = [s for s in listings(DEBUG) if s.startswith("import json\nimport logging")]
    doc = "返回这次练习离全对还差的题数。"
    with TemporaryDirectory(prefix="练习记录 ") as tmp:
        folder = Path(tmp)
        script = folder / "remaining.py"
        script.write_text(pure, encoding="utf8")
        base = execute(script)
        assert base.returncode == 0 and base.stdout.splitlines() == [doc, "2"] and not base.stderr
        definition = pure.split("print(remaining_questions.__doc__)")[0]
        twice = 'values = [remaining_questions(8, 10), remaining_questions(8, 10)]\nprint(values)'
        repeats = []
        for noisy in (False, True):
            body = definition
            if noisy:
                body = replace_once(body, "    return question_count", '    print("正在计算")\n    return question_count')
            script.write_text(body + twice, encoding="utf8")
            result = execute(script)
            lines = result.stdout.splitlines()
            assert result.returncode == 0 and not result.stderr
            assert lines == (["正在计算", "正在计算"] if noisy else []) + ["[2, 2]"]
            repeats.append(lines)

        (folder / "practice_tools.py").write_text(helper, encoding="utf8")
        script = folder / "report_log.py"
        cases = []
        for name, count in [("小齐", 0), ("小林", 1)]:
            for level in ("INFO", "WARNING"):
                body = replace_once(logger, 'wanted = "小齐"', f'wanted = "{name}"')
                body = replace_once(body, "level=logging.INFO", "level=logging." + level)
                script.write_text(body, encoding="utf8")
                result = execute(script)
                assert result.returncode == 0, result.stderr
                report = json.loads(result.stdout)
                assert report == dict(record_count=count, total_correct=8*count, total_questions=10*count,
                                      met_count=count, accuracy=0.8 if count else None)
                events = []
                if level == "INFO":
                    events.append("INFO 输入通过校验，共 2 条")
                    if count:
                        events.append("INFO 筛选命中 1 条")
                if not count:
                    events.append("WARNING 筛选命中 0 条")
                assert result.stderr.splitlines() == events
                cases.append(dict(wanted=name, level=level, report=report, events=events))
        # A bad record outside the requested subset must still fail validation.
        invalid = replace_once(logger, '"correct": 1}', '"correct": True}')
        script.write_text(invalid, encoding="utf8")
        failure = execute(script)
        assert failure.returncode != 0 and not failure.stdout and "第 2 条" in failure.stderr
        assert "布尔" in failure.stderr and "输入通过校验" not in failure.stderr

        script.write_text(logger, encoding="utf8")
        redirection = "python -X utf8 report_log.py > report.json 2> events.txt"
        if os.name == "nt":
            shell = "cmd"
            args = [os.environ["COMSPEC"], "/d", "/c", redirection]
        else:
            shell = "sh"
            args = ["sh", "-c", redirection]
        env = dict(os.environ, PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"])
        subprocess.run(args, cwd=folder, env=env, check=True, capture_output=True, timeout=30)
        report = json.loads((folder/"report.json").read_text("utf8"))
        events = (folder/"events.txt").read_text("utf8").splitlines()
        assert report == cases[0]["report"] and events == cases[0]["events"]
    return dict(python=sys.version.split()[0], source={p.name:digest(p) for p in (FUNCTIONS, DEBUG)},
                docstring_run=base.stdout.splitlines(), repeated_calls=repeats, cases=cases,
                rejected_before_filter=dict(exit=failure.returncode, error=failure.stderr.splitlines()[-1]),
                redirected=dict(shell=shell, report=report, events=events))


if __name__ == "__main__":
    assert __debug__
    result = check()
    write(HERE/"function-log-source.json", result)
    print(result["repeated_calls"], len(result["cases"]), result["redirected"]["shell"])
