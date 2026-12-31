"""Read-only release verification. Only create a fresh output directory for the checked site."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPO = "DocJlm/llm-from-zero"
ASSETS = f"https://github.com/{REPO}/releases/download/"
PREFIX = "/llm-from-zero/"
CHART = "labs/archive-checksums.txt"
LIMIT = 1_000_000_000
BLOCK = 1024 * 1024


def need(condition, message):
    if not condition:
        raise ValueError(message)


def valid_hash(s):
    return isinstance(s, str) and re.fullmatch("[a-f0-9]{64}", s) is not None


def archive_name(commit):
    need(re.fullmatch("[a-f0-9]{40}", commit), "Expected the complete source commit")
    return f"llm-from-zero-pages-{commit}.tar.gz"


def public_tag(tag):
    need(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag), "Select a final vMAJOR.MINOR.PATCH tag")


def safe_name(key):
    p = PurePosixPath(key)
    need(p.parts and not p.is_absolute() and p.as_posix() == key and
         not any(s.startswith(".") or s.endswith((" ", ".")) for s in p.parts) and
         not re.search(r"[\\:\x00-\x1f]", key), "Unexpected archive path")
    return key


def checksum(stream, limit, output=None):
    h, total = sha256(), 0
    for block in iter(lambda: stream.read(BLOCK), b""):
        total += len(block)
        need(total <= limit, "Byte budget exceeded")
        h.update(block)
        if output is not None:
            output.write(block)
    return total, h.hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return checksum(stream, LIMIT)[1]


def contract(root=ROOT):
    spec = json.loads((root/"scripts/pages-downloads.json").read_bytes())
    entries = json.loads((root/"docs/.vitepress/theme/data/catalog.json").read_bytes())
    expected = {"zh-cn/"+p["slug"]+".html" for p in entries}
    need(len(expected) == len(entries) > 0, "Catalog pages must be unique")
    chart = (root/"docs/public"/CHART).read_bytes()
    labs = {}
    for line in chart.decode("utf8").splitlines():
        key, name = line.split("  ", 1)
        need(valid_hash(key) and name not in labs and name.startswith("labs/") and name.endswith(".zip"),
             "Malformed or repeated lab archive")
        labs[safe_name(name)] = key
    release = {}
    for item in spec["release"]:
        path = item["path"]
        filename = PurePosixPath(path).name
        need(filename not in release and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*\.zip", filename)
             and 0 < item["bytes"] < 2**31 and labs.get(path) == item["sha256"], "Inconsistent release entry")
        release[filename] = item
    need(len({k.casefold() for k in release}) == len(release) > 0, "Ambiguous release names")
    need(not ({r["path"] for r in spec["history"]} & labs.keys()), "Historical archive in current list")
    return dict(catalog=expected, chart=sha256(chart).hexdigest(), labs=labs, release=release)


def inspect_site(files, urls, tag, spec):
    # Keys are relative paths in the final Pages root. Check both distribution channels.
    pages = spec["catalog"]
    required = pages | {"index.html", "404.html", "sitemap.xml", "hashmap.json", CHART}
    need(required <= files.keys(), "Required page or site metadata missing")
    need(files[CHART][1] == spec["chart"], "Different checksum list")
    release = spec["release"]
    omitted = {row["path"] for row in release.values()}
    expected = {k:h for k,h in spec["labs"].items() if k not in omitted}
    local = {k:h for k,(_,h) in files.items() if k.lower().endswith(".zip")}
    need(expected == local, "Wrong ZIP set or bytes on Pages")
    remote = {ASSETS+tag+"/"+k for k in release}
    links = {v for v in urls if v.startswith(ASSETS)}
    need(links == remote, "Wrong tag or missing Release destination")
    linked = set()
    for url in urls:
        if url in remote:
            continue
        parts = urlsplit(url)
        if not parts.path.lower().endswith(".zip"):
            continue
        if parts.netloc and parts.hostname != "docjlm.github.io":
            continue
        path = unquote(parts.path)
        need(path.startswith(PREFIX) and path[len(PREFIX):] in expected, "Broken local ZIP reference")
        linked.add(path[len(PREFIX):])
    need(linked == set(expected), "Readers cannot reach all site ZIPs")
    need(sum(size for size,_ in files.values()) <= LIMIT, "Site too large")
    return dict(pages=len(pages), files=len(files), local=len(local), remote=len(remote),
                bytes=sum(size for size,_ in files.values()))


def anchors(data):
    return set(re.findall(r'<a\b[^>]*?\shref="([^"]+)"', data.decode("utf8")))


def restore(archive, expected, dest, tag, spec):
    need(valid_hash(expected) and digest(archive) == expected, "Unapproved archive digest")
    dest.mkdir()
    files, folded, urls = {}, set(), set()
    remaining = LIMIT
    with tarfile.open(archive, "r:gz") as tf:
        for item in tf:
            key = safe_name(item.name)
            need(item.type in (tarfile.REGTYPE, tarfile.AREGTYPE) and not item.linkname and not item.issparse(),
                 "Only plain files are permitted")
            need(key.casefold() not in folded and 0 <= item.size <= remaining, "Duplicate or oversized entry")
            folded.add(key.casefold())
            remaining -= item.size
            path = dest / key
            path.parent.mkdir(exist_ok=True, parents=True)
            with tf.extractfile(item) as inp, path.open("xb") as out:
                row = checksum(inp, item.size, out)
            need(row[0] == item.size, "Truncated site member")
            files[key] = row
            if key.endswith(".html"):
                urls.update(anchors(path.read_bytes()))
        # Force the gzip trailer to be read. Never copy trailing objects to the deployment.
        tf.fileobj.seek(tf.offset)
        padding = tf.fileobj.read(11265)
        need(1024 <= len(padding) <= 11264 and not padding.strip(b"\0"), "Malformed end of tar")
    return inspect_site(files, urls, tag, spec), files


def public_metadata(tag, commit, expected, spec, info, resolved):
    public_tag(tag)
    need(valid_hash(expected) and resolved == commit, "Release tag and reviewed source differ")
    need(info.get("tag_name") == tag and info.get("draft") is False and info.get("prerelease") is False
         and info.get("published_at"), "Release must already be public and final")
    records = verified_uploads(commit, expected, spec, info.get("assets"))
    for name, item in records.items():
        need(item.get("browser_download_url") == ASSETS+tag+"/"+name, "Misdirected asset: "+name)
    return records


def verified_uploads(commit, expected, spec, assets):
    """Compare a draft or a published release with the same approved file inventory."""
    key = archive_name(commit)
    need(valid_hash(expected), "Invalid reviewed digest")
    need(isinstance(assets, list) and all(isinstance(r, dict) and isinstance(r.get("name"), str)
                                         for r in assets), "Invalid release assets")
    records = {r["name"]: r for r in assets}
    need(len(records) == len(assets), "Duplicate asset name")
    approved = {**spec["release"], key: dict(sha256=expected)}
    need(records.keys() == approved.keys(), "Release asset names differ from the reviewed inventory")
    for name, row in approved.items():
        r = records[name]
        need(r.get("state") == "uploaded", "Incomplete upload: "+name)
        need(r.get("digest") == "sha256:"+row["sha256"], "Release digest mismatch: "+name)
        need(type(r.get("size")) is int, "Invalid release size: " + name)
        if name == key:
            need(0 < r["size"] <= LIMIT, "Wrong payload size")
        else:
            need(r["size"] == row["bytes"], "Release size mismatch: "+name)
    return records


def get_json(path):
    req = Request(f"https://api.github.com/repos/{REPO}/"+path, headers={"Accept":"application/vnd.github+json"})
    with urlopen(req, timeout=60) as r:
        return json.load(r)


def listed_assets(release_id, expected_count, fetch):
    """Read the uploaded assets, including a possible extra page after a full page."""
    need(type(release_id) is int and release_id > 0, "Invalid release ID")
    per_page = 100
    assets = []
    # At most one request beyond a full inventory. Fail on excess rather than
    # continuing through an unexpectedly large or repeating response.
    for page in range(1, expected_count // per_page + 2):
        batch = fetch(f"releases/{release_id}/assets?per_page={per_page}&page={page}")
        need(isinstance(batch, list) and len(batch) <= per_page, "Invalid release asset page")
        assets.extend(batch)
        need(len(assets) <= expected_count, "Unexpected extra release asset")
        if len(batch) < per_page:
            break
    need(len(assets) == expected_count, "Incomplete release asset list")
    return assets


def checked_release(tag, commit, expected, spec):
    public_tag(tag)
    info = get_json("releases/tags/" + tag)
    resolved = get_json("commits/" + tag)["sha"]
    embedded = public_metadata(tag, commit, expected, spec, info, resolved)
    assets = listed_assets(info.get("id"), len(embedded), get_json)
    listed = public_metadata(tag, commit, expected, spec, dict(info, assets=assets), resolved)
    same_uploads(embedded, listed)
    return listed


def same_uploads(embedded, listed):
    # Download counters and other presentation fields can change between requests.
    need(embedded.keys() == listed.keys(), "Inconsistent release asset names")
    identities = set()
    for name, item in embedded.items():
        asset_id = item.get("id")
        other = listed[name]
        need(type(asset_id) is int and asset_id > 0 and asset_id not in identities
             and type(other.get("id")) is int and asset_id == other["id"] and item["size"] == other["size"],
             "Inconsistent release asset identity: " + name)
        identities.add(asset_id)


def obtain(url, size, stream=None):
    # Use the same anonymous download addresses the book exposes to readers.
    with urlopen(url, timeout=120) as response:
        need(response.status == 200 and response.geturl().startswith("https://"), "Expected an HTTPS download")
        return checksum(response, size, stream)


def materialize(records, tag, commit, expected, dest, spec, download=obtain):
    for name, row in spec["release"].items():
        received = download(records[name]["browser_download_url"],row["bytes"])
        need(received == (row["bytes"], row["sha256"]), "Changed reader asset: "+name)
    payload = records[archive_name(commit)]
    with TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp)/"site.tar.gz"
        with path.open("xb") as out:
            received = download(payload["browser_download_url"],payload["size"],out)
        need(received == (payload["size"], expected), "Transferred site differs from reviewed artifact")
        return restore(path,expected,dest,tag,spec)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory in the runner's temporary area")
    args = parser.parse_args()
    env = os.environ
    tag, commit, expected = env["GITHUB_REF_NAME"], env["GITHUB_SHA"], env["APPROVED_SHA256"]
    public_tag(tag)
    need(env["GITHUB_EVENT_NAME"] == "workflow_dispatch" and env["GITHUB_REPOSITORY"] == REPO
         and env["GITHUB_REF"] == "refs/tags/"+tag and env["PUBLIC_REPO"] == "public", "Not a public tag dispatch")
    need(subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip() == commit,
         "Wrong checkout")
    spec = contract()
    records = checked_release(tag,commit,expected,spec)
    report, _ = materialize(records,tag,commit,expected,args.output,spec)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
