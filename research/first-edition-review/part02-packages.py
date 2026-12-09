"""Windows CPython replay of the two final lesson 202 blocks using a local pinned wheel."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
UTIL = runpy.run_path(str(HERE / "part02-workflow.py"))
WHEEL = HERE.parents[1] / ".references/service-20261210/cowsay-6.1-py3-none-any.whl"
SHA = "274b1e6fc1b966d53976333eb90ac94cb07a450a700b455af9fbdf882244b30a"
PROBE = "from importlib.util import find_spec;s=find_spec('cowsay');print(s.origin if s else '-')"


def run_at(exe, cwd, args, status=0):
    return UTIL["run"]([exe, *args], cwd, status=status)


def check(folder, installed):
    project = folder / "llm-study"
    project.mkdir(parents=True)
    blocks = UTIL["fences"]("python-install-environments")
    run_at(sys.executable, project, ["-m", "venv", ".venv"])
    exe = project / ".venv/Scripts/python.exe"
    if installed:
        run_at(exe, project, ["-m", "pip", "install", "--no-index", "--no-deps", WHEEL])
    demo = UTIL["save"](project, "cow_demo.py", blocks[22])
    locate = UTIL["save"](project, "locate_package.py", blocks[-2])
    local = project / "cowsay.py"
    site = project / ".venv/Lib/site-packages"
    genuine = site / "cowsay/__init__.py"

    def normalize(line):
        return line.replace(str(project), "<project>").replace("\\", "/")

    def trial(shadow):
        info = run_at(exe, project, ["-m", "pip", "show", "cowsay"], int(not installed))
        if installed:
            assert "Version: 6.1" in info.stdout
            assert Path(next(line[10:] for line in info.stdout.splitlines() if line.startswith("Location: "))) == site
        else:
            assert "not found" in info.stderr
        deps = run_at(exe, project, ["-m", "pip", "check"]).stdout.strip()
        assert "No broken requirements" in deps
        expected = local if shadow else genuine if installed else None
        found = run_at(exe, folder, [locate]).stdout.splitlines()
        assert found == ["解释器 " + str(exe), "候选文件 " + str(expected) if expected else "没有找到 cowsay"]
        assert run_at(exe, project, [locate]).stdout.splitlines() == found
        from_parent = run_at(exe, folder, ["-c", PROBE]).stdout.strip()
        assert from_parent == (str(genuine) if installed else "-")
        result = run_at(exe, folder, [demo], int(shadow or not installed))
        last = result.stderr.splitlines()[-1] if result.stderr else ""
        if shadow:
            assert "AttributeError" in last and "cow" in last
        elif not installed:
            assert "ModuleNotFoundError" in last and "cowsay" in last
        else:
            assert "Hello, Python!" in result.stdout and "^__^" in result.stdout
        return dict(shadow=shadow, pip_show_exit=info.returncode, pip_check=deps,
                    locate=normalize(found[-1]), parent_command=normalize(from_parent),
                    demo_exit=result.returncode, error=normalize(last))

    clean = trial(False)
    local.write_bytes(b"# An empty, local practice file.\n")
    shadow = trial(True)
    local.rename(project / "my_practice.py")
    assert trial(False) == clean
    if installed:
        outputs = []
        for command in blocks[-1].splitlines():
            outputs.append(UTIL["powershell"]("pwsh", project, command + "\nexit $LASTEXITCODE"))
        assert "Version: 6.1" in outputs[0] and clean["pip_check"] in outputs[1]
        assert clean["locate"] in normalize(outputs[2]) and "Hello, Python!" in outputs[3]
    return dict(installed=installed, pip=run_at(exe, project, ["-m", "pip", "--version"]).stdout.split()[1],
                scripts={p.name: sha256(p.read_bytes()).hexdigest() for p in (demo, locate)},
                cases=[clean, shadow], after_rename_matches_clean=True, powershell_commands=4 if installed else 0)


if __name__ == "__main__":
    if not __debug__ or os.name != "nt":
        raise RuntimeError("Windows with assertions required")
    assert sha256(WHEEL.read_bytes()).hexdigest() == SHA
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONSAFEPATH"):
        os.environ.pop(key, None)
    os.environ.update(PYTHONDONTWRITEBYTECODE="1", PIP_NO_INDEX="1", PIP_CONFIG_FILE=os.devnull)
    with TemporaryDirectory() as tmp:
        cases = [check(Path(tmp) / ("已安装 项目" if flag else "空 项目"), flag) for flag in (False, True)]
    result = dict(python=sys.version, cases=cases, source=UTIL["sources"], wheel=WHEEL.name,
                  metadata="https://pypi.org/pypi/cowsay/6.1/json", wheel_sha256=SHA,
                  scope="临时 venv，依赖只从本地 wheel 安装。路径前缀已替换。未执行其他平台命令。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    print(cases)
