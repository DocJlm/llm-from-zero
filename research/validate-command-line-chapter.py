"""Run the actual standalone program printed in the CLI chapter, in a temp dir."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "docs/zh-cn/course/02-computer-python/command-line-and-config.md"
blocks = re.findall(r"```python\n(.*?)\n```", source.read_text(encoding="utf-8"), re.S)
program = blocks[0]
checks = [
    ([], 0, "准备查看： 全部", "达标比例： 0.8"),
    (["--learner", "小林", "--target-rate", "0.9"], 0, "准备查看： 小林", "达标比例： 0.9"),
    (["--learner", "小林 同学"], 0, "准备查看： 小林 同学", "达标比例： 0.8"),
    (["--show-config"], 0, "还没有读取练习数据", ""),
    (["--target-rate", "0"], 0, "达标比例： 0.0", ""),
    (["--help"], 0, "--show-config", "--target-rate"),
    (["--target-rate", "hello"], 2, "invalid float value", ""),
    (["--target-rate", "1.2"], 2, "必须在 0 到 1 之间", ""),
    (["--target-rate", "nan"], 2, "必须在 0 到 1 之间", ""),
    (["--show-config", "true"], 2, "unrecognized arguments", ""),
    (["--learner"], 2, "expected one argument", ""),
]
with tempfile.TemporaryDirectory(prefix="llm0-cli-") as folder:
    script = Path(folder) / "options_demo.py"
    script.write_text(program, encoding="utf-8")
    for args, expected_code, expected_text, second in checks:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), *args],
            cwd=folder, capture_output=True, encoding="utf-8", check=False,
        )
        assert result.returncode == expected_code, (args, result)
        output = result.stdout if expected_code == 0 else result.stderr
        assert expected_text in output and second in output, (args, output)
        if expected_code:
            assert result.stdout == "", (args, result.stdout)
        if args == ["--help"]:
            assert "准备查看：" not in result.stdout
print(json.dumps({"source": str(source.relative_to(ROOT)), "standalone_program_cases": len(checks),
                  "result": "passed", "python": sys.version.split()[0],
                  "scope": "Actual first fenced program only; subprocess UTF-8; temporary files removed"},
                 ensure_ascii=False, indent=2))
