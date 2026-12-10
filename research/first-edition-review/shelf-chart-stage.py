"""Rehearse the complete local Pages layout after adding the chart images and reader package."""
from importlib import import_module
from pathlib import Path
import re
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

stage=import_module("joint-evidence-stage")
stage.STEM="shelf-chart"
stage.RECEIPT=HERE/"shelf-chart-stage.json"


def build():
    source=stage.git("rev-parse","HEAD")
    stage.base.confirm(source,source)
    assert not stage.git("status","--porcelain","--","labs")
    build_log=ROOT/"tmp/shelf-edition-build.log"
    test_log=ROOT/"tmp/shelf-edition-test.log"
    log=build_log.read_text(encoding="utf-8-sig")
    seconds=float(re.search(r"build complete in ([0-9.]+)s",log)[1])
    test=test_log.read_text(encoding="utf-8-sig")
    counts={k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\r?$",test,re.M)}
    assert counts["tests"]==counts["pass"]==618 and sum(counts.values())==1236
    write(HERE/"shelf-chart-build.json",dict(commit=source,command="npm.cmd run build -- --outDir <local-candidate>",
          exit=0,seconds=seconds,log_sha256=digest(build_log),large_chunks_warning="larger than 500" in log,
          docs_tree=stage.git("rev-parse",source+":docs"),labs_tree=stage.git("rev-parse",source+":labs")))
    write(HERE/"shelf-chart-test.json",dict(commit=source,command="npm.cmd test",exit=0,log_sha256=digest(test_log),**counts))
    stage.build()
    assert not stage.git("diff","--name-only",source,"HEAD","--","labs") and not stage.git("status","--porcelain","--","labs")


def check(folder):
    record=stage.verify(folder)
    normal=read(HERE/"shelf-chart-build.json")
    assert normal["labs_tree"]==stage.git("rev-parse",record["commit"]+":labs")
    files=import_module("pages-rehearsal").compare_downloads(folder,normal,record)
    static=import_module("production-links-20261209")
    static.DIST=folder/"pages"
    audit=static.check()
    ordinary=read(HERE/"shelf-chart-site.json")
    assert (audit["page_count"],audit["kinds"],audit["body_local_links"],audit["local_fragments"])==(
        ordinary["pages"],ordinary["kinds"],ordinary["body_links"],ordinary["fragments"])
    assert not audit["mismatches"] and not audit["unresolved_body_targets"]
    assert files["checked_zip_targets"]==155
    write(HERE/"shelf-chart-stage-files.json",dict(commit=record["commit"],files=files,pages=audit["page_count"],
          body_links=audit["body_local_links"],fragments=audit["local_fragments"],kinds=audit["kinds"]))
    print(files["site_zip_targets"],files["assets"],files["site_bytes"],files["html"])


if __name__=="__main__":
    assert __debug__
    if len(sys.argv)==1: build()
    else: check(Path(sys.argv[1]).resolve(strict=True))
