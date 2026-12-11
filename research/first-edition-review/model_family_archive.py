"""Package the CPU examples linked from the early model-family lab pages."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from part16_reader_archive import ROOT, pack

HERE = Path(__file__).resolve().parent
NAME = "model-family-experiments"
PUBLIC = ROOT / "docs/public/labs" / NAME
ARCHIVE = PUBLIC / (NAME + ".zip")
MANIFEST = HERE / "model-family-archive.json"
REFERENCE = HERE / "source-lab-replay-20261211.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def example_args(row):
    script, flag, old_target = row["example"]["args"]
    return [script, flag, f"lab{row['lab']}-result" + Path(old_target).suffix]


def build():
    rows = read(REFERENCE)["runs"]
    pages = {page["slug"]: page for page in read(ROOT / "docs/.vitepress/theme/data/catalog.json")}
    sources = [ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md"]
    guide = [
        "模型家族实验包",
        "",
        "先选一项实验。解压后，打开能同时看到 START.txt 和 labs 的文件夹，在这里打开终端。",
        "下面的命令按 Python 3.12 编写。先输入 python --version 看版本，再看所选实验的依赖。",
        "标为标准库的五项可直接运行。Lab14 使用 NumPy，其余十项使用 CPU 版 PyTorch。",
        "依赖的安装步骤和可调参数见对应实验页及目录中的 README.md。各实验可分别安装。",
        "每条运行命令都会写出一份新结果。重做时改用新的结果名，保留上一次的文件以便对照。",
        "目录内原有的 reference、validation 或 runs 文件记录以往结果。你新生成的结果在 START.txt 旁。",
        "",
    ]
    for row in rows:
        args = example_args(row)
        folder = Path(args[0]).parent
        page = pages[row["slug"]]
        assert page["code"] in (args[0], folder.as_posix()) and page["kind"] == "lab"
        tracked = subprocess.check_output(["git", "ls-files", "-z", "--", folder.as_posix()], cwd=ROOT)
        files = [ROOT / name.decode() for name in tracked.split(b"\0") if name]
        assert ROOT / args[0] in files and ROOT / folder / "README.md" in files
        assert all(p.suffix in {".py", ".md", ".json", ".txt"} and p.is_file() for p in files)
        sources.extend(files)
        dependency = "Python 标准库" if row["stdlib_only"] else ("NumPy" if row["lab"] == 14 else "CPU 版 PyTorch")
        title = page["title"].removeprefix(f"Lab {row['lab']}：")
        guide.extend([f"Lab{row['lab']}　{title}（{dependency}）", "python -X utf8 " + " ".join(args)])
        if row["check"]:
            guide.append("python -X utf8 " + " ".join(row["check"]["args"]))
        if row["verify_saved"]:
            guide.append("python -X utf8 " + row["verify_saved"]["args"][0] + " " + args[-1] + "/report.json")
        guide.append("")
    guide.extend([
        "Qwen3 的八份配置、固定版本来源、配置哈希及 Apache 2.0 原许可均在 labs/24-qwen3 中。",
        "Qwen3 的可选分词模板还需单独取得该节列出的固定分词器文件。上面的默认实验使用包内数据。",
        "项目许可见 LICENSE.md，来源与改编说明见 THIRD_PARTY_NOTICES.md。",
    ])
    pack(NAME, ARCHIVE, sources, "\n".join(guide) + "\n", MANIFEST)
    checksum = sha256(ARCHIVE.read_bytes()).hexdigest()
    (PUBLIC / "SHA256SUMS.txt").write_bytes(f"{checksum}  {ARCHIVE.name}\n".encode())


if __name__ == "__main__":
    build()
