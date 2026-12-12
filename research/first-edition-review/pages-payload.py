"""Rehearse a Pages payload locally and stream every member back. Never upload it."""
from argparse import ArgumentParser
from collections import Counter
from gzip import GzipFile
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
from stat import FILE_ATTRIBUTE_REPARSE_POINT
import tarfile
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, digest, read, write


def plain(path):
    st = path.lstat()
    assert not path.is_symlink() and not getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT, path
    assert path.is_dir() or (path.is_file() and st.st_nlink == 1), path


def enumerate_files(root):
    plain(root)
    for f in sorted(root.iterdir()):
        plain(f)
        if f.is_dir():
            yield from enumerate_files(f)
        else:
            yield f


def safe(name):
    parts = PurePosixPath(name).parts
    return bool(parts and not name.startswith("/") and not any(s.startswith(".") for s in parts)
                and PurePosixPath(name).as_posix() == name and not any(c in name for c in "\\:\0"))


def inventory(stage, stem):
    receipt = read(HERE / (stem+"-stage.json"))
    assert not receipt["uploaded"] and receipt["manifest_sha256"] == digest(stage/"manifest.json")
    inputs = read(stage/"manifest.json")
    assert not inputs["uploaded"] and inputs["tag"] == "first-edition-rehearsal"
    root = stage/"pages"
    data, skipped = {}, {}
    for f in enumerate_files(root):
        relative = f.relative_to(root)
        key = relative.as_posix()
        row = (f.stat().st_size, digest(f))
        if any(s.startswith(".") for s in relative.parts):
            skipped[key] = row
            continue
        assert safe(key), key
        data[key] = row
    assert not set(data) & set(skipped)
    assert len(data) == len(set(k.casefold() for k in data))
    assert len(data)+len(skipped) == inputs["files"]
    full = sorted([name, *row] for name,row in {**data, **skipped}.items())
    raw = json.dumps(full,ensure_ascii=False,separators=(",",":")).encode()
    assert sha256(raw).hexdigest() == receipt["trees"]["pages"]["sha256"]
    assert sum(row[1] for row in full) == inputs["bytes"]
    assert {"index.html","zh-cn/index.html","sitemap.xml","404.html","hashmap.json"} <= data.keys()
    for name in skipped:
        assert PurePosixPath(name).name == ".gitignore"
    for name in data:
        if name.endswith(".html"):
            assert ".gitignore" not in re.findall(r'\b(?:src|href)="[^"]*/([^"/]+)"', (root/name).read_text("utf8"))
    assert not data.keys() & {z["path"] for z in inputs["release"] + inputs["historicalOnly"]}
    for item in inputs["release"]:
        f = stage/"release"/item["name"]
        assert f.stat().st_size == item["bytes"] and digest(f) == item["sha256"]
    return receipt, data, skipped


def pack(root, data, target):
    # Build one gzip member, with fixed times and no inherited local usernames or paths.
    with target.open("xb") as out, GzipFile(filename="", fileobj=out, mode="wb", compresslevel=1, mtime=0) as z:
        with tarfile.open(fileobj=z, mode="w|", format=tarfile.PAX_FORMAT) as archive:
            for name in sorted(data):
                header = tarfile.TarInfo(name)
                header.size = data[name][0]
                header.mode = 0o644
                with (root/name).open("rb") as f:
                    archive.addfile(header, f)
        return z.tell()


def replay(path, data, tar_bytes):
    names = set()
    with GzipFile(filename=path, mode="rb") as src:
        with tarfile.open(fileobj=src, mode="r|") as archive:
            for member in archive:
                name = member.name
                assert safe(name) and name not in names and member.isfile() and not member.linkname
                assert name in data and member.size == data[name][0]
                names.add(name)
                with archive.extractfile(member) as f:
                    h = sha256()
                    for block in iter(lambda: f.read(1<<20), b""):
                        h.update(block)
                    assert h.hexdigest() == data[name][1], name
        # Read through the trailer to check gzip CRC and the original stream length.
        assert not src.read().strip(b"\0")
        assert src.tell() == tar_bytes
    assert names == data.keys()


def check(folder, stem):
    receipt, data, skipped = inventory(folder, stem)
    size = sum(s for s, _ in data.values())
    assert size <= 1_000_000_000
    tmp = ROOT/"tmp"
    assert shutil.disk_usage(tmp).free > size + (200 << 20)
    with TemporaryDirectory(dir=tmp) as work:
        artifact = Path(work)/"pages.tar.gz"
        raw = pack(folder/"pages", data, artifact)
        replay(artifact, data, raw)
        result = dict(commit=receipt["commit"], stage_tree=receipt["trees"]["pages"],
                      driver=digest(Path(__file__)), python=platform.python_version(), files=len(data),
                      skipped=skipped, bytes=size, tar_bytes=raw, gzip_bytes=artifact.stat().st_size,
                      gzip_sha256=digest(artifact), files_checked=len(data),
                      suffixes=dict(Counter(Path(n).suffix for n in data)), uploaded=False,
                      scope="Local gzip and tar round trip. No Actions runner, hosting or public download tested.")
    write(HERE/(stem+"-payload.json"), result)
    print(len(data), size, raw, result["gzip_bytes"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("stem")
    a = parser.parse_args()
    if not re.fullmatch("[a-z0-9-]+", a.stem):
        parser.error("invalid evidence name")
    check(a.stage.resolve(strict=True), a.stem)
