"""Freeze one local stage as a transportable Pages package. Does not publish anything."""
from argparse import ArgumentParser
from hashlib import sha1, sha256
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from record_sets import TABLES, inspect_records
from site_release import ASSETS, REPO, ROOT, anchors, archive_name, contract, digest, inspect_site, need, public_tag, safe_name

sys.path.insert(0, str(ROOT/"research/first-edition-review"))
payload = import_module("pages-payload")
SOURCES = ["docs","labs","scripts","tests","package.json","package-lock.json","preview.config.mjs"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf8").strip()


def tree(index):
    rows = sorted([name, size, h] for name,(size,h) in index.items())
    raw = json.dumps(rows, ensure_ascii=False, separators=(",",":")).encode()
    return dict(files=len(rows),bytes=sum(r[1] for r in rows),sha256=sha256(raw).hexdigest())


def public_files(commit):
    """stage-pages copies the filesystem, including paths ignored by Git."""
    result = {}
    raw = subprocess.check_output(["git", "ls-tree", "-rz", commit+":docs/public"], cwd=ROOT)
    for entry in raw.decode("utf8").rstrip("\0").split("\0"):
        meta, path = entry.split("\t", 1)
        mode, kind, blob = meta.split()
        need(mode in ("100644", "100755") and kind == "blob" and path not in result,
             "Unexpected public tree entry")
        result[path] = blob
    root = ROOT/"docs/public"
    current = {f.relative_to(root).as_posix() for f in payload.enumerate_files(root)}
    need(current == result.keys(), "Public directory differs from the selected Git tree")
    return result


def verify_public(commit, stage, pages, release, history):
    known = public_files(commit)
    moved = {r["path"]: name for name,r in release.items()}
    archived = {r["path"] for r in history}
    omitted = moved.keys() | archived
    need(omitted <= known.keys() and not omitted.intersection(pages),
         "Unexpected staged copy of a moved or historical download")
    for key, expected in known.items():
        if key in archived:
            continue
        if key in moved:
            file = stage/"release"/moved[key]
        else:
            need(key in pages, "Missing public file in stage: "+key)
            file = stage/"pages"/key
        # Compare bytes as actually shipped, without applying any Git clean filters.
        h = sha1(f"blob {file.stat().st_size}\0".encode())
        with file.open("rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                h.update(block)
        need(h.hexdigest() == expected, "Staged public bytes differ from Git: "+key)
    return dict(tracked=len(known),included=len(known)-len(omitted),
                release=len(moved),historical=len(archived))


def repository_targets(urls, commit):
    """Resolve linked files and directories against the actual release history."""
    base = f"https://github.com/{REPO}/"
    refs, targets = set(), {}
    for url in sorted(urls):
        if not url.startswith(base):
            continue
        route = urlsplit(url).path[len("/" + REPO + "/"):]
        action, _, tail = route.partition("/")
        if action not in {"blob", "tree", "edit"}:
            continue
        ref, _, encoded = tail.partition("/")
        path = unquote(encoded, errors="strict")
        need(path and "\\" not in path and all(s not in {"", ".", ".."} for s in path.split("/"))
             and not any(ord(c) < 32 for c in path), "Invalid repository path: " + url)
        if ref == "main":
            ref = commit
        else:
            need(re.fullmatch("[0-9a-f]{40}", ref), "Unknown repository revision: " + url)
            refs.add(ref)
        targets[(action, ref, path)] = "tree" if action == "tree" else "blob"
    for ref in sorted(refs):
        result = subprocess.run(["git", "merge-base", "--is-ancestor", ref, commit],
                                cwd=ROOT, capture_output=True)
        need(result.returncode == 0, "Revision outside release history: " + ref)
    entries = []
    if targets:
        keys = sorted(targets)
        query = "".join(f"{ref}:{path}\n" for _, ref, path in keys)
        results = subprocess.check_output(
            ["git", "cat-file", "--batch-check=%(objecttype) %(objectname)"],
            input=query.encode(), cwd=ROOT).decode().splitlines()
        for key, value in zip(keys, results, strict=True):
            need(re.fullmatch(targets[key] + " [a-f0-9]{40}", value),
                 "Incorrect repository target: " + "/".join(key))
            entries.append([*key, value])
    raw = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode()
    return dict(routes=len(entries), fixed_revisions=sorted(refs), sha256=sha256(raw).hexdigest())


def inspect_stage(stage, commit):
    """Rescan the staged files without creating a tarball or changing the stage."""
    need(__debug__, "Do not disable Python assertions")
    name = archive_name(commit)
    need(git("rev-parse", commit+"^{commit}") == commit, "Unknown source commit")
    inputs = [*SOURCES, *TABLES, "publishing/prepare.py", "publishing/record_sets.py",
              "publishing/site_release.py", ".github/workflows/pages.yml"]
    objects = dict(zip(inputs,git("rev-parse",*[commit+":"+s for s in inputs]).splitlines(),strict=True))
    need(not git("diff","--name-only",commit,"--",*inputs), "Source changed since selected commit")
    need(not git("ls-files","--others","--exclude-standard","--",*inputs), "Untracked build input")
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
            ignored[key] = [size, digest(f)]
            continue
        files[safe_name(key)] = (size, digest(f))
        if key.endswith(".html"):
            urls.update(anchors(f.read_bytes()))
    need(len({p.casefold() for p in files}) == len(files), "Case collision")
    site = inspect_site(files,urls,tag,spec)
    targets = repository_targets(urls, commit)
    assets = {f.relative_to(stage/"release").as_posix():(f.stat().st_size,digest(f))
              for f in payload.enumerate_files(stage/"release")}
    need(assets == {k:(r["bytes"],r["sha256"]) for k,r in spec["release"].items()}, "Wrong staged assets")
    expected = [dict(row, name=key, url=ASSETS+tag+"/"+key) for key,row in spec["release"].items()]
    history = json.loads((ROOT/"scripts/pages-downloads.json").read_bytes())["history"]
    need(manifest["release"] == expected and manifest["historicalOnly"] == history,
         "Inconsistent staged manifest")
    staged = {**files,**ignored}
    public = verify_public(commit, stage, staged, spec["release"], history)
    records = inspect_records(commit, stage, spec["release"], rehearsal)
    trees = dict(pages=tree(staged),release=tree(assets))
    need(all(trees["pages"][k] == manifest[k] for k in ("bytes","files")), "Unexpected stage size")
    need(trees["release"]["bytes"] == manifest["releaseBytes"], "Unexpected release size")
    stamp = digest(stage/"manifest.json")
    inventory = dict(commit=commit, tag=tag, rehearsal=rehearsal, uploaded=False, git_objects=objects, public=public,
                     manifest_sha256=stamp, trees=trees, site=site, excluded=ignored, repository=targets,
                     records=records,
                     tree_deployed=tree(files), package=name, driver=digest(Path(__file__)),
                     consumer=digest(ROOT/"publishing/site_release.py"), packer=digest(Path(payload.__file__)))
    return inventory, files


def make(stage, commit, out, prior=None):
    receipt, files = inspect_stage(stage, commit)
    if prior:
        old = json.loads(prior.read_bytes())
        need(old["uploaded"] is False and old["commit"] == commit
             and old["manifest_sha256"] == receipt["manifest_sha256"] and old["trees"] == receipt["trees"],
             "Different stage than earlier review")
        need(all(receipt["git_objects"][k] == h for k,h in old["git_objects"].items()),
             "Different source than earlier review")
    out.mkdir(exist_ok=False)
    archive = out/receipt["package"]
    length = payload.pack(stage/"pages",files,archive)
    payload.replay(archive,files,length)
    receipt.update(tar_bytes=length, gzip_bytes=archive.stat().st_size, gzip_sha256=digest(archive))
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
