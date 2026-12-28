"""Find or verify retired test ZIP copies with a byte-identical historical Git source."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = "f8eadcb676b64590f547eb3be1f9f5b7e2d67b64"
HOME = Path(os.environ["LOCALAPPDATA"]) / "llm-from-zero"
FOLDERS = [x["folder"] for x in json.loads((HERE / "preview-files-20261227.json").read_bytes())["groups"][:2]]
RECEIPT = Path(__file__).with_suffix(".json")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def directory(folder):
    assert folder in FOLDERS
    path = HOME / folder / "docs/public/labs"
    assert path.is_absolute() and path.resolve(strict=True) == path and path.is_relative_to(HOME)
    return path


def read(path, parent):
    assert path.resolve(strict=True) == path and path.is_relative_to(parent) and path.suffix == ".zip"
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_file_attributes & 1024
    return path.read_bytes()


def inspect():
    candidates = {}
    for folder in FOLDERS:
        parent = directory(folder)
        for path in sorted(parent.rglob("*.zip")):
            data = read(path, parent)
            oid = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            key = (oid, path.relative_to(HOME / folder).as_posix())
            candidates.setdefault(key, []).append(folder)
    if not candidates:
        return []
    names = sorted({key[1] for key in candidates})
    log = git("log", "--format=commit:%H", "--no-renames", "--raw", "--no-abbrev", REFERENCE, "--", *names)
    matches = []
    for line in log.decode("utf8").splitlines():
        if line.startswith("commit:"):
            ref = line[7:]
        elif line.startswith(":"):
            info, name = line.split("\t")
            oid = info.split()[3]
            for folder in candidates.pop((oid, name), []):
                path = HOME / folder / name
                data = read(path, directory(folder))
                assert data == git("show", ref + ":" + name)
                matches.append(dict(folder=folder, source=name, revision=ref, oid=oid, bytes=len(data),
                                    sha256=hashlib.sha256(data).hexdigest()))
    return matches


def verify(rows):
    assert len(rows) == 18 and sum(x["bytes"] for x in rows) == 159810668
    assert len(set((row["source"], row["folder"]) for row in rows)) == len(rows)
    for row in rows:
        ref, source = row["revision"], row["source"]
        git("merge-base", "--is-ancestor", ref, REFERENCE)
        assert git("rev-parse", ref + ":" + source).decode().strip() == row["oid"]
        data = git("show", ref + ":" + source)
        assert len(data) == row["bytes"] and hashlib.sha256(data).hexdigest() == row["sha256"]


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    if sys.argv[1:] == ["--inventory"]:
        entries = inspect()
        verify(entries)
        with RECEIPT.open("xb") as file:
            file.write((json.dumps(entries, indent=2) + "\n").encode())
    elif len(sys.argv) == 1:
        entries = json.loads(RECEIPT.read_bytes())
        verify(entries)
    else:
        raise SystemExit("run without arguments for offline verification")
    print(len(entries), len({x["oid"] for x in entries}), sum(x["bytes"] for x in entries))
