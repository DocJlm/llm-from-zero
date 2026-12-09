"""Rehearse packaging with the same Lab10 inputs except for the reviewed component styles."""
from datetime import datetime,timezone
from importlib import import_module
from pathlib import Path
import os
import subprocess
import sys
import time
from part17_reader_zip import ROOT,HERE,digest,read,write

stager = import_module("search-parts-stage")
git = stager.git
component = "docs/.vitepress/theme/components/DocumentSplits.vue"


def confirm(base,head):
    assert not git("status","--porcelain","--",*stager.INPUTS)
    assert git("diff","--name-only",base,head,"--",*stager.INPUTS) == component
    old,new = [git("show",s+":"+component).partition("<style scoped>") for s in (base,head)]
    assert old[:2] == new[:2] and old[1] and old[2] != new[2]
    assert "@container (max-width: 34em)" in new[2] and "@container (max-width: 19em)" in new[2]


def main(mode):
    base = read(HERE/"split-ties-build.json")["commit"]
    head = git("rev-parse","HEAD")
    confirm(base,head)
    assert mode in ("stage","test")
    cmd = ["npm.cmd" if os.name=="nt" else "npm"]
    cmd += ["run","stage:pages","--","first-edition-rehearsal"] if mode=="stage" else ["test"]
    log = ROOT/".references/split-ties-fit"/(mode+".log")
    log.parent.mkdir(parents=True, exist_ok=True)
    before = set((ROOT/"tmp").glob("pages-*"))
    started = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    with log.open("wb") as out:
        run = subprocess.run(cmd,cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
    seconds = round(time.monotonic()-start,3)
    run.check_returncode()
    confirm(base,head)
    text = log.read_text("utf8",errors="replace")
    report = dict(commit=head, regular=base, command=" ".join(cmd), started=started,
                  seconds=seconds, exit=run.returncode, log_sha256=digest(log),
                  style_change=component, runner=digest(Path(__file__)))
    if mode=="stage":
        folder, = set((ROOT/"tmp").glob("pages-*"))-before
        assert folder.resolve().parent == (ROOT/"tmp").resolve() and folder.name in text
        manifest = folder/"manifest.json"
        data = read(manifest)
        assert data["uploaded"] is False and data["tag"]=="first-edition-rehearsal"
        report.update(assets=len(data["release"]),site_bytes=data["bytes"],uploaded=False,
                      manifest_sha256=digest(manifest),large_chunks_warning="larger than 500" in text)
        print(folder)
    else:
        for k in ("pass","fail","skipped","cancelled"):
            line, = [s for s in text.splitlines() if s.startswith("# "+k+" ")]
            report[k] = int(line.split()[-1])
        assert report["pass"]==600 and report["fail"]==report["skipped"]==report["cancelled"]==0
    write(HERE/("split-ties-fit-"+mode+".json"),report)
    print(report)


if __name__=="__main__":
    assert __debug__
    main(sys.argv[1])
