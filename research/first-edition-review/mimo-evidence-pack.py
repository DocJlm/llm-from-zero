"""Build the reader archive and replay only its extracted contents."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from part17_reader_zip import ROOT, HERE, digest, write

LAB = ROOT / "labs/190-mimo-evidence"
PUBLIC = ROOT / "docs/public/labs/mimo-25-26"
ARCHIVE = PUBLIC / "mimo-evidence-v1.zip"
MEMBERS = {name: LAB / name for name in ("README.md", "facts.json", "run.py", "check.py", "THIRD_PARTY_NOTICES.md")}
MEMBERS["LICENSE.md"] = ROOT / "LICENSE.md"


def packed():
    result = BytesIO()
    with ZipFile(result, "w") as z:
        for name, path in sorted(MEMBERS.items()):
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    return result.getvalue()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    payload = packed()
    if args.build:
        ARCHIVE.write_bytes(payload)
        (PUBLIC / "SHA256SUMS.txt").write_bytes(f"{digest(ARCHIVE)}  {ARCHIVE.name}\n".encode())
    assert ARCHIVE.read_bytes() == payload
    assert (PUBLIC / "SHA256SUMS.txt").read_text().split() == [digest(ARCHIVE), ARCHIVE.name]
    with TemporaryDirectory() as directory, ZipFile(ARCHIVE) as z:
        assert z.testzip() is None and z.namelist() == sorted(MEMBERS)
        for name, source in MEMBERS.items():
            assert z.read(name) == source.read_bytes()
            (Path(directory) / name).write_bytes(z.read(name))
        def call(*argv, expected=0):
            result = subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", *argv], cwd=directory,
                                    capture_output=True, timeout=15)
            assert result.returncode == expected, result.stderr
            return result.stdout
        call("check.py")
        results = {}
        for edition in ("v25", "pro"):
            results[edition] = [json.loads(call("run.py","geometry",edition,str(p)))
                                for p in (0,128,129,4096,1048576)]
        for args in (("pro", "-1"), ("v25","1048577"), ("v25","1","--batch","0")):
            call("run.py","geometry",*args,expected=2)
        result = dict(archive=ARCHIVE.name, bytes=ARCHIVE.stat().st_size, sha256=digest(ARCHIVE),
                      files={k:digest(v) for k,v in MEMBERS.items()}, cases=results,
                      tables=json.loads(call("run.py","tables")), prefix=json.loads(call("run.py","prefix","--seed","3")),
                      invalid_cli_cases=3, unittest_cases=4, python=sys.version.split()[0])
        write(HERE / "mimo-evidence-pack.json", result)
        print(result["bytes"], result["sha256"])


if __name__ == "__main__":
    main()
