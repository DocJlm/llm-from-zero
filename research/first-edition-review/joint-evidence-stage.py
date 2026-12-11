"""Rehearse only. Bind this local Pages tree and release assets to the reviewed normal build."""
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from part17_reader_zip import ROOT, HERE, read, digest, write

base = import_module("search-parts-stage")
git = base.git
TAG = "first-edition-rehearsal"
STEM = "joint-evidence"
RECEIPT = Path(__file__).with_suffix(".json")


def rehearsal_root():
    base_path = Path(os.environ.get("LLM_BOOK_REVIEW_DIR") or ROOT/"tmp")
    if not base_path.is_absolute():
        raise ValueError("LLM_BOOK_REVIEW_DIR must be absolute")
    return base_path.resolve(strict=True)


def tree(folder):
    assert folder.is_dir() and not folder.is_symlink()
    rows = []
    for path in folder.rglob("*"):
        assert not path.is_symlink(), path
        if path.is_dir():
            continue
        assert path.is_file(), path
        rows.append([path.relative_to(folder).as_posix(), path.stat().st_size, digest(path)])
    assert rows
    # Sort on the literal relative names, not platform-specific Path ordering.
    rows.sort()
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return dict(files=len(rows), bytes=sum(r[1] for r in rows), sha256=sha256(data).hexdigest())


def identify(folder):
    data = read(folder/"manifest.json")
    assert data["uploaded"] is False and data["tag"] == TAG
    result = {k:tree(folder/k) for k in ("pages","release")}
    assert result["pages"]["files"] == data["files"] and result["pages"]["bytes"] == data["bytes"]
    assert result["release"]["files"] == len(data["release"]) and result["release"]["bytes"] == data["releaseBytes"]
    return result


def inputs(commit):
    return {item:git("rev-parse", commit+":"+item) for item in base.INPUTS}


def build():
    normal = read(HERE/(STEM+"-build.json"))
    tests = read(HERE/(STEM+"-test.json"))
    assert normal["commit"] == tests["commit"] and tests["pass"] == 618
    assert normal["exit"] == tests["exit"] == tests["fail"] == tests["skipped"] == 0
    head = git("rev-parse","HEAD")
    ids = inputs(normal["commit"])
    base.confirm(normal["commit"],head)
    assert inputs(head) == ids
    work = rehearsal_root()
    before = set(work.glob("pages-*"))
    cmd = ["npm.cmd" if os.name=="nt" else "npm","run","stage:pages","--",TAG]
    log = ROOT/".references"/STEM/"stage.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    with log.open("wb") as out:
        proc = subprocess.run(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)
    seconds = round(time.monotonic()-start,3)
    proc.check_returncode()
    base.confirm(normal["commit"],git("rev-parse","HEAD"))
    folder, = set(work.glob("pages-*"))-before
    text = log.read_text("utf8",errors="replace")
    assert folder.resolve().parent == work.resolve() and folder.name in text
    print(folder,flush=True)
    trees = identify(folder)
    report = dict(commit=head, regular=normal["commit"], git_objects=ids, command=" ".join(cmd),
                  started=started, seconds=seconds, exit=proc.returncode, log_sha256=digest(log),
                  manifest_sha256=digest(folder/"manifest.json"), trees=trees,
                  assets=trees["release"]["files"], site_bytes=trees["pages"]["bytes"],
                  large_chunks_warning="larger than 500" in text, uploaded=False,
                  runner=digest(Path(__file__)), input_checker=digest(Path(base.__file__)))
    write(RECEIPT,report)
    print(report)


def verify(folder):
    folder = folder.resolve(strict=True)
    assert folder.parent == rehearsal_root() and folder.name.startswith("pages-")
    row = read(RECEIPT)
    assert digest(Path(__file__)) == row["runner"] and digest(Path(base.__file__)) == row["input_checker"]
    assert row["git_objects"] == inputs(row["commit"]) == inputs(row["regular"])
    assert digest(folder/"manifest.json") == row["manifest_sha256"]
    assert identify(folder) == row["trees"], "staged content differs"
    return row


if __name__=="__main__":
    assert __debug__
    if len(sys.argv)==1:
        build()
    else:
        assert len(sys.argv)==2
        print(verify(Path(sys.argv[1]))["trees"])
