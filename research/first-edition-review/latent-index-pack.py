"""Build a deterministic reader ZIP from the measured LSI example."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from part17_reader_zip import ROOT, digest

LAB = Path("labs/199-latent-index")
DESTINATION = ROOT / "docs/public/labs/latent-index/latent-index.zip"


def build():
    files = [Path("LICENSE.md"), Path("THIRD_PARTY_NOTICES.md")]
    files.extend(LAB / name for name in ("README.md", "latent_index.py", "observed.json", "replay.py"))
    members = {path.as_posix(): (ROOT / path).read_bytes() for path in files}
    members["START.txt"] = (
        "在能看到 labs 的目录打开终端。用 Python 3.10 或更新版本即可重算九档余弦。\n"
        "python -X utf8 labs/199-latent-index/replay.py\n"
        "python -X utf8 labs/199-latent-index/replay.py --rank 3\n"
        "python -X utf8 labs/199-latent-index/replay.py --rank 2 --threshold 0.95\n"
        "另用 NumPy 从原始计数重新分解的方法及来源见 labs/199-latent-index/README.md。\n"
    ).encode()
    raw = BytesIO()
    with ZipFile(raw, "w") as archive:
        for name, contents in sorted(members.items()):
            entry = ZipInfo("latent-index/" + name, (2026, 12, 12, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, contents, compress_type=ZIP_DEFLATED)
    with ZipFile(raw) as archive:
        assert len(archive.infolist()) == len(members)
        for name, contents in members.items():
            assert archive.read("latent-index/" + name) == contents
    return raw.getvalue()


if __name__ == "__main__":
    data = build()
    assert data == build()
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    temporary = DESTINATION.with_suffix(".tmp")
    temporary.write_bytes(data)
    temporary.replace(DESTINATION)
    print(len(data), digest(DESTINATION))
