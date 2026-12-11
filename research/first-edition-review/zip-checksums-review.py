"""Bind the two local builds and check the published list against the bytes of each reader download."""
import argparse
from hashlib import sha256
from importlib import import_module
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

stage_tools = import_module("joint-evidence-stage")
git = stage_tools.git
STEM = "zip-checksums"
CHART = "labs/archive-checksums.txt"


def receipt(name):
    return HERE / f"{STEM}-{name}.json"


def stage_build(work, expected):
    stage_tools.base.confirm(expected, git("rev-parse", "HEAD"))
    for kind in ("test", "build"):
        path = ROOT / "tmp" / f"{STEM}-production-{kind}.log"
        log = path.read_text("utf-8", errors="replace")
        data = dict(commit=expected, log_sha256=digest(path))
        if kind == "test":
            counts = {k:int(v) for k,v in re.findall(r"(?m)^# (tests|pass|fail|skipped|cancelled|todo) (\d+)",log)}
            assert counts["pass"] == counts["tests"] > 0 and all(counts[k] == 0 for k in ("fail","skipped","cancelled","todo"))
            assert "the reader list distinguishes equal filenames" in log
            data.update(counts)
        else:
            data["seconds"] = float(re.search(r"build complete in ([0-9.]+)s", log)[1])
            assert (work/"normal"/CHART).read_bytes() == (ROOT/"docs/public"/CHART).read_bytes()
            data["large_chunks_warning"] = "larger than 500" in log
        write(receipt(kind), data)
    existing = set(work.glob("pages-*"))
    log_path = ROOT/".references"/STEM/"stage.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["npm.cmd" if os.name=="nt" else "npm","run","stage:pages","--",stage_tools.TAG]
    started = time.monotonic()
    with log_path.open("wb") as log:
        subprocess.run(cmd, cwd=ROOT, env={**os.environ,"LLM_BOOK_REVIEW_DIR":str(work)},
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    seconds = time.monotonic()-started
    stage_tools.base.confirm(expected, git("rev-parse", "HEAD"))
    folder, = set(work.glob("pages-*")) - existing
    trees = stage_tools.identify(folder)
    assert folder.name in log_path.read_text("utf-8") and trees["release"]["files"] > 0
    write(receipt("stage"), dict(regular=expected,commit=expected,git_objects=stage_tools.inputs(expected),
          command=cmd,log_sha256=digest(log_path),manifest_sha256=digest(folder/"manifest.json"),
          trees=trees,uploaded=False,seconds=round(seconds,3),checker_sha256=digest(Path(__file__))))
    print(folder, trees["pages"], flush=True)


def check(folder, ports):
    rehearsal = read(receipt("stage"))
    assert digest(folder/"manifest.json")==rehearsal["manifest_sha256"]
    inventory = read(receipt("downloads"))
    active = {row["path"]:row["sha256"] for row in inventory["files"]}
    manifest = read(folder/"manifest.json")
    release = {row["path"]:row for row in manifest["release"]}
    assert not manifest["uploaded"] and release.keys() <= active.keys()
    assert not {row["path"] for row in manifest["historicalOnly"]} & active.keys()
    source = (ROOT/"docs/public"/CHART).read_bytes()
    lines = source.decode("utf-8").splitlines()
    parsed = {}
    for line in lines:
        checksum, path = line.split("  ", 1)
        assert re.fullmatch(r"[0-9a-f]{64}",checksum) and path not in parsed
        parsed[path] = checksum
    assert list(parsed)==sorted(active) and parsed==active
    browser = read(receipt("release"))
    assert browser["commit"]==rehearsal["regular"] and browser["manifest_sha256"]==rehearsal["manifest_sha256"]
    chosen = {row["name"]:row for row in browser["browser"]["saved"]}
    assert {r["name"] for r in release.values()}==chosen.keys()
    for path,item in release.items():
        assert chosen[item["name"]]["sha256"]==parsed[path]
    colocated = []
    for path, checksum in active.items():
        folder_with_zip = (ROOT / "docs/public" / path).parent
        candidates = [p for p in folder_with_zip.iterdir() if p.is_file() and p.suffix.lower() != ".zip"
                      and ("sum" in p.name.lower() or "sha256" in p.name.lower())]
        if any(checksum.encode() in p.read_bytes().lower() for p in candidates):
            colocated.append(path)
    sources=[]
    for tree,port in zip((folder.parent/"normal",folder/"pages"), ports, strict=True):
        with urlopen(f"http://127.0.0.1:{port}/llm-from-zero/"+CHART,timeout=30) as response:
            assert response.status==200 and response.read()==source==(tree/CHART).read_bytes()
        checker=import_module("production-links-20261209")
        checker.DIST=tree
        links=checker.check()
        assert not links["mismatches"] and not links["unresolved_body_targets"]
        sources.append(dict(pages=links["page_count"],local_links=links["body_local_links"],fragments=links["local_fragments"]))
    assert sources[0]==sources[1]
    commands=read(receipt("commands"))
    assert commands["download_sha256"]==active["labs/answer-windows/answer-windows.zip"]
    assert all(commands["browser"]["touchVisits"][i]["port"]==port for i,port in enumerate(ports))
    result=dict(same_directory_checksum_matches=len(colocated),
                release_with_same_directory_checksum=sum(p in release for p in colocated),content_commit=rehearsal["regular"],chart_sha256=sha256(source).hexdigest(),
                rows=len(lines),bytes=len(source),builds=sources,release_files=len(release),
                retained_files=len(active)-len(release),historical_excluded=len(manifest["historicalOnly"]),
                zip_anchors=browser["book_zip_anchors"],archive_audit_sha256=digest(receipt("downloads")),
                stage_clicks_sha256=digest(receipt("release")),commands_sha256=digest(receipt("commands")))
    write(receipt("verified"),result)
    print(result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    build = commands.add_parser("stage")
    build.add_argument("directory", type=Path)
    build.add_argument("content_commit")
    verify = commands.add_parser("check")
    verify.add_argument("directory", type=Path)
    verify.add_argument("--ports", nargs=2, type=int, required=True)
    args = parser.parse_args()
    directory = args.directory.resolve(strict=True)
    if args.action == "stage":
        stage_build(directory, args.content_commit)
    else:
        check(directory, args.ports)
