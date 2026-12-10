"""Tie the local Pages layout to this production build and inspect its real download rewrites."""
from importlib import import_module
from pathlib import Path
import re
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

stage = import_module("joint-evidence-stage")
stage.STEM = "gpt4-omni"
stage.RECEIPT = HERE / "gpt4-omni-stage.json"


def build(build_log, test_log):
    commit = stage.git("rev-parse", "HEAD")
    stage.base.confirm(commit,commit)
    output = build_log.read_text(encoding="utf8")
    elapsed = float(re.search(r"build complete in ([0-9.]+)s", output)[1])
    counts = {k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|cancelled|skipped) (\d+)\r?$",
                                             test_log.read_text(encoding="utf8"),re.M)}
    assert counts == {"tests":618, "pass":618, "fail":0, "cancelled":0, "skipped":0}
    write(HERE/"gpt4-omni-build.json",dict(commit=commit,command="npm.cmd run build",exit=0,seconds=elapsed,
                                           log_sha256=digest(build_log),large_chunks_warning="larger than 500" in output))
    write(HERE/"gpt4-omni-test.json",dict(commit=commit,command="npm.cmd test",exit=0,log_sha256=digest(test_log),**counts))
    stage.build()


def check(folder):
    staged=stage.verify(folder)
    deployment=import_module("pages-rehearsal")
    files=deployment.compare_downloads(folder,read(HERE/"gpt4-omni-build.json"),staged)
    static=import_module("production-links-20261209")
    static.DIST=folder/"pages"
    result=static.check()
    ordinary=read(HERE/"gpt4-omni-site.json")
    assert result["kinds"]==ordinary["counts"] and result["page_count"]==files["catalog_html"]==ordinary["pages"]
    assert not result["mismatches"] and not result["unresolved_body_targets"]
    assert result["body_local_links"]==ordinary["body_links"] and result["local_fragments"]==ordinary["local_fragments"]
    assert files["checked_zip_targets"]==read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")["archives"]
    write(HERE/"gpt4-omni-stage-files.json",dict(commit=staged["commit"],files=files,
         body_local_links=result["body_local_links"],local_fragments=result["local_fragments"],kinds=result["kinds"]))
    print(files["site_zip_targets"],files["assets"],files["site_bytes"],files["html"])


def browser(cli):
    script = HERE / "gpt4-omni-stage-reader.js"
    seen = import_module("kimi-sparse").exercise(cli, script)
    assert not seen["errors"] and len(seen["visits"]) == 8
    archives = read(ROOT / "research/reader-archive-audit-v1/production-downloads.json")["files"]
    by_name = {Path(a["path"]).name:a for a in archives}
    for visit in seen["visits"]:
        name = visit["filename"]
        if name:
            file = ROOT / "tmp" / ("staged-omni-" + str(visit["width"]) + "-" + name)
            visit["sha256"] = digest(file)
            assert visit["sha256"] == by_name[name]["sha256"]
    write(HERE / "gpt4-omni-stage-browser.json", dict(script=digest(script), visits=seen["visits"], errors=seen["errors"]))
    print(len(seen["visits"]), "staged visits")


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--browser":
        browser(sys.argv[2])
    elif len(sys.argv)==3:
        build(Path(sys.argv[1]),Path(sys.argv[2]))
    else:
        check(Path(sys.argv[1]).resolve(strict=True))
