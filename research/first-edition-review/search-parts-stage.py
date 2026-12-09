"""Create one local Pages rehearsal. No tag, upload, or visibility change."""
from datetime import datetime, timezone
from pathlib import Path
import os
import subprocess
import time
from part17_reader_zip import ROOT, HERE, digest, read, write

INPUTS = ["docs","scripts","tests","package.json","package-lock.json","preview.config.mjs"]


def git(*args):
    return subprocess.check_output(["git", *args],cwd=ROOT).decode("utf8").strip()


def confirm(source, target):
    assert not git("diff","--name-only",source,target,"--",*INPUTS)
    assert not git("status","--porcelain","--",*INPUTS)


def stage():
    base = read(HERE/"search-parts-build.json")
    head = git("rev-parse","HEAD")
    confirm(base["commit"], head)
    tag = "first-edition-rehearsal"
    cmd = ["npm.cmd" if os.name=="nt" else "npm", "run", "stage:pages", "--", tag]
    log = ROOT/".references/search-parts/stage.log"
    log.parent.mkdir(parents=True,exist_ok=True)
    work = ROOT/"tmp"
    before = set(work.glob("pages-*"))
    started = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    with log.open("wb") as out:
        result = subprocess.run(cmd,cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
    seconds = round(time.monotonic()-start,3)
    result.check_returncode()
    confirm(base["commit"], head)
    folder, = set(work.glob("pages-*"))-before
    assert folder.resolve().parent == work.resolve()
    manifest = folder/"manifest.json"
    data = read(manifest)
    text = log.read_text("utf8",errors="replace")
    assert folder.name in text and not data["uploaded"] and data["tag"] == tag
    report = dict(commit=head, regular=base["commit"], same_inputs=INPUTS, command=" ".join(cmd),
                  started=started, seconds=seconds, exit=result.returncode, log_sha256=digest(log),
                  assets=len(data["release"]), site_bytes=data["bytes"], manifest_sha256=digest(manifest),
                  large_chunks_warning="larger than 500" in text, script=digest(Path(__file__)), uploaded=False)
    write(Path(__file__).with_suffix(".json"),report)
    print(folder,report)


if __name__ == "__main__":
    assert __debug__
    stage()
