"""Freeze one local stage as a transportable Pages package. Does not publish anything."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from site_release import ASSETS, ROOT, anchors, archive_name, contract, digest, inspect_site, need, public_tag, safe_name

sys.path.insert(0, str(ROOT/"research/first-edition-review"))
payload = import_module("pages-payload")
SOURCES = ["docs","labs","scripts","tests","package.json","package-lock.json","preview.config.mjs"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf8").strip()


def tree(index):
    rows = sorted([name, size, h] for name,(size,h) in index.items())
    raw = json.dumps(rows, ensure_ascii=False, separators=(",",":")).encode()
    return dict(files=len(rows),bytes=sum(r[1] for r in rows),sha256=sha256(raw).hexdigest())


def make(stage, commit, out, prior=None):
    need(__debug__, "Do not disable Python assertions")
    name = archive_name(commit)
    need(git("rev-parse", commit+"^{commit}") == commit, "Unknown source commit")
    objects = dict(zip(SOURCES,git("rev-parse",*[commit+":"+s for s in SOURCES]).splitlines(),strict=True))
    need(not git("diff","--name-only",commit,"--",*SOURCES), "Source changed since selected commit")
    need(not git("ls-files","--others","--exclude-standard","--",*SOURCES), "Untracked build input")
    payload.plain(stage)
    payload.plain(stage/"manifest.json")
    manifest = json.loads((stage/"manifest.json").read_bytes())
    tag = manifest["tag"]
    rehearsal = tag == "first-edition-rehearsal"
    if not rehearsal:
        public_tag(tag)
    need(manifest["uploaded"] is False, "Expected a local stage")
    spec = contract()
    pages, files, ignored, urls = stage/"pages", {}, {}, set()
    for f in payload.enumerate_files(pages):
        rel = f.relative_to(pages)
        key = rel.as_posix()
        size = f.stat().st_size
        if rel.name == ".gitignore":
            safe_name(rel.parent.as_posix())
            ignored[key] = (size, digest(f))
            continue
        files[safe_name(key)] = (size, digest(f))
        if key.endswith(".html"):
            urls.update(anchors(f.read_bytes()))
    need(len({p.casefold() for p in files}) == len(files), "Case collision")
    site = inspect_site(files,urls,tag,spec)
    assets = {f.relative_to(stage/"release").as_posix():(f.stat().st_size,digest(f))
              for f in payload.enumerate_files(stage/"release")}
    need(assets == {k:(r["bytes"],r["sha256"]) for k,r in spec["release"].items()}, "Wrong staged assets")
    expected = [dict(row, name=key, url=ASSETS+tag+"/"+key) for key,row in spec["release"].items()]
    history = json.loads((ROOT/"scripts/pages-downloads.json").read_bytes())["history"]
    need(manifest["release"] == expected and manifest["historicalOnly"] == history,
         "Inconsistent staged manifest")
    trees = dict(pages=tree({**files,**ignored}),release=tree(assets))
    need(all(trees["pages"][k] == manifest[k] for k in ("bytes","files")), "Unexpected stage size")
    need(trees["release"]["bytes"] == manifest["releaseBytes"], "Unexpected release size")
    stamp = digest(stage/"manifest.json")
    if prior:
        old = json.loads(prior.read_bytes())
        need(old["uploaded"] is False and old["commit"] == commit and old["manifest_sha256"] == stamp
             and old["trees"] == trees, "Different stage than earlier review")
        need(all(objects[k] == h for k,h in old["git_objects"].items()), "Different source than earlier review")
    out.mkdir(exist_ok=False)
    archive = out/name
    length = payload.pack(pages,files,archive)
    payload.replay(archive,files,length)
    receipt = dict(commit=commit, tag=tag, rehearsal=rehearsal, uploaded=False, git_objects=objects,
                   manifest_sha256=stamp, trees=trees, site=site, excluded=ignored,
                   tree_deployed=tree(files), package=name, tar_bytes=length, gzip_bytes=archive.stat().st_size,
                   gzip_sha256=digest(archive), driver=digest(Path(__file__)),
                   consumer=digest(ROOT/"publishing/site_release.py"), packer=digest(Path(payload.__file__)))
    (out/"receipt.json").write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
    return receipt


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--source",required=True,help="Full SHA of the reviewed stage inputs")
    parser.add_argument("--out",type=Path,required=True,help="New directory for the site package and local receipt")
    parser.add_argument("--prior",type=Path,help="Compare with an existing stage review")
    args = parser.parse_args()
    print(json.dumps(make(args.stage.resolve(strict=True),args.source,args.out,args.prior),indent=2))
