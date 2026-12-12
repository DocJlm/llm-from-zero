"""Generate the reader view and its offline practice package from the same fixed ranking report."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from part17_reader_zip import ROOT, read

LAB = ROOT / "labs/199-latent-index"
VIEW = ROOT / "docs/.vitepress/theme/data/ranked-documents.json"
DEST = ROOT / "docs/public/labs/latent-index/ranked-documents.zip"

sys.path.insert(0, str(LAB))
from compare_rankings import collect, REPORT


def replace(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == contents:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(contents)
        temporary = Path(stream.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def build():
    source = REPORT.with_suffix(".py")
    recorded = read(REPORT)
    assert sha256(source.read_bytes()).hexdigest() == recorded["source_script_sha256"]
    assert sha256(REPORT.read_bytes()).hexdigest() == read(REPORT.with_name("lsi-crosscheck-20261212.json"))["equal_replay_sha256"]
    view = collect(recorded)
    chart = (json.dumps(view, separators=(",", ":")) + "\n").encode()
    files = [LAB / "compare_rankings.py", LAB / "RANKINGS.md", REPORT, source,
             ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md"]
    members = {path.relative_to(ROOT).as_posix(): path.read_bytes() for path in files}
    members["START.txt"] = (
        "打开能同时看到 labs 和 research 的目录。用 Python 3.10 或更新版本的标准库执行下面两条命令。\n"
        "python -X utf8 labs/199-latent-index/compare_rankings.py\n"
        "python -X utf8 labs/199-latent-index/compare_rankings.py --collection CISI --query 11\n"
        "输出含义、查回原标注和用 NumPy 重新拟合的步骤，见 labs/199-latent-index/RANKINGS.md。\n"
    ).encode()
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, body in sorted(members.items()):
            entry = ZipInfo("ranked-documents/" + name, (2026,12,12,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, body, compress_type=ZIP_DEFLATED)
    with ZipFile(buffer) as archive:
        assert len(archive.namelist()) == len(members)
        for name, body in members.items():
            assert archive.read("ranked-documents/" + name) == body
    return chart, buffer.getvalue()


if __name__ == "__main__":
    view, package = build()
    assert (view, package) == build()
    replace(VIEW, view)
    replace(DEST, package)
    print(len(view), len(package), sha256(package).hexdigest())
