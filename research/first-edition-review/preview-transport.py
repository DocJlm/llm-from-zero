"""Exercise a reviewed local Pages preview through the real packer and consumer. No public inputs or outputs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha1, sha256
from http.client import HTTPConnection
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote

from part17_reader_zip import ROOT, HERE, read, write

sys.path.insert(0, str(ROOT/"publishing"))
from prepare import git, payload, tree, SOURCES
from site_release import (anchors, archive_name, checksum, contract, digest, inspect_site, need,
                          PREFIX, safe_name)
import check_local
import check_site


class Inputs:
    """Read from an explicit map only. The packer uses root / member_name."""
    def __init__(self, paths):
        self.paths = paths

    def __truediv__(self, name):
        return self.paths[name]


def inventory(work, stem):
    stamp = work/"pages-preview.json"
    payload.plain(work)
    payload.plain(stamp)
    source = read(stamp)
    head = source["commit"]
    name = archive_name(head)
    tag = source["tag"]
    assert tag == "first-edition-rehearsal" and source["kind"] == "pages"
    assert source["deployable"] is False and source["uploaded"] is False
    assert source["driver"] == digest(HERE/"local-book-preview.mjs")
    prior = HERE/(stem+"-checked.json")
    proof = read(prior)
    assert proof["commit"] == head and proof["local_only"] and not proof["deployable"] and not proof["uploaded"]
    index, assets = [HERE/(stem+"-"+suffix+".json") for suffix in ("index", "assets-pages")]
    for f in (index, assets):
        assert digest(f) == proof["inputs"][f.name] and read(f)["commit"] == head
    assert digest(stamp) == read(index)["localPreview"]["pages"] == read(assets)["stamp"]
    assert git("rev-parse",head+"^{commit}") == head
    assert source["publicTree"] == git("rev-parse",head+":docs/public")
    assert not git("diff","--name-only",head,"--",*SOURCES)
    assert not git("ls-files","--others","--exclude-standard","--",*SOURCES)
    objs = dict(zip(SOURCES,git("rev-parse",*[head+":"+s for s in SOURCES]).splitlines(),strict=True))
    public = ROOT/"docs/public"
    known = {}
    for row in subprocess.check_output(["git","ls-tree","-rz",head+":docs/public"],cwd=ROOT).decode().rstrip("\0").split("\0"):
        meta, key = row.split("\t")
        mode, kind, blob = meta.split()
        assert mode in ("100644","100755") and kind == "blob" and key not in known
        known[key] = blob
    assert len(known) == source["checkedFiles"]
    paths, rows, urls, ignored = {}, {}, set(), {}
    for f in payload.enumerate_files(work/"pages"):
        key = f.relative_to(work/"pages").as_posix()
        row = f.stat().st_size, digest(f)
        if f.name == ".gitignore":
            safe_name(key.rsplit("/",1)[0])
            assert key in known
            ignored[key] = row
            continue
        paths[safe_name(key)] = f
        rows[key] = row
        if key.endswith(".html"):
            urls.update(anchors(f.read_bytes()))
    physical = tree({**rows,**ignored})
    assert source["tree"] == {k:physical[k] for k in ("files","bytes")}
    plan = read(ROOT/"scripts/pages-downloads.json")
    omitted = {item["path"]:item for item in plan["release"] + plan["history"]}
    assert len(omitted) == len(plan["release"]) + len(plan["history"])
    mapped = {}
    for item in source["virtual"]:
        key = safe_name(item["path"])
        assert key not in rows and key not in mapped and key not in omitted and known[key] == item["git"]
        assert re.fullmatch(r"labs/.+\.(png|txt|json)",key) or (key.endswith(".zip") and item["bytes"] >= (1<<20))
        mapped[key] = item
    assert not omitted.keys() & rows.keys() and omitted.keys() <= known.keys()
    assert len(known) == len(omitted) + len(mapped) + source["copied"]
    payload.plain(public)
    for key, blob in known.items():
        f = public/key
        payload.plain(f)
        assert f.resolve(strict=True) == f
        raw = f.read_bytes()
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == blob, key
        row = len(raw),sha256(raw).hexdigest()
        if key in omitted:
            assert row == (omitted[key]["bytes"],omitted[key]["sha256"]), key
        elif key in mapped:
            assert mapped[key]["bytes"] == row[0]
            if key.endswith(".zip"):
                assert row[1] == mapped[key]["sha256"]
            paths[key],rows[key] = f,row
        else:
            assert rows.get(key,ignored.get(key)) == row, key
    order = sha256()
    for key in mapped:
        order.update((rows[key][1]+"  "+key+"\n").encode())
    assert order.hexdigest() == read(assets)["sha256_list"]
    full = tree({**rows,**ignored})
    assert source["logical"] == {k:full[k] for k in ("files","bytes")}
    assert len(set(k.casefold() for k in rows)) == len(rows)
    spec = contract()
    site = inspect_site(rows,urls,tag,spec)
    downloads = {k:public/v["path"] for k,v in spec["release"].items()}
    evidence = dict(commit=head,tag=tag,rehearsal=True,deployable=False,uploaded=False,
                    git_objects=objs,package=name,preview_sha256=digest(stamp),review_sha256=digest(prior),
                    physical=physical,mapped=tree({k:rows[k] for k in mapped}),logical=full,
                    excluded=ignored,site=site,tree_deployed=tree(rows),git_blobs_checked=len(known),
                    excluded_history=len(plan["history"]),release=tree({k:(v["bytes"],v["sha256"])
                    for k,v in spec["release"].items()}),driver=digest(Path(__file__)),
                    packer=digest(Path(payload.__file__)),consumer=digest(ROOT/"publishing/site_release.py"))
    return evidence,rows,Inputs(paths),downloads


def remaining(port, rows, planned):
    """Check everything outside the main reader probe, including audio, lazy JS, fonts and local ZIPs."""
    conn = HTTPConnection("127.0.0.1",port,timeout=60)
    plan = check_site.page_paths()
    other = {}
    kinds = Counter()
    try:
        for key in sorted(rows):
            path = PREFIX + quote(plan.get(key,(None,key))[1],safe="/@-._~")
            if path in planned:
                assert rows[key] == tuple(planned[path][1:]), path
                continue
            assert path not in other
            conn.request("GET",path,headers={"Accept-Encoding":"identity"})
            with conn.getresponse() as response:
                assert response.status == 200, (path,response.status)
                value = checksum(response,rows[key][0])
                assert value == rows[key], path
            other[path] = value
            kinds[Path(key).suffix] += 1
    finally:
        conn.close()
    assert len(other)+len(planned) == len(rows)
    assert sum(s for s,_ in other.values())+sum(s for _,s,_ in planned.values()) == tree(rows)["bytes"]
    return dict(**tree(other),suffixes=dict(sorted(kinds.items())))


class MeasureArchive:
    """Discard the first gzip stream while computing its exact size and digest."""
    def __init__(self):
        self.length = 0
        self.hash = sha256()

    def open(self, mode):
        assert mode == "xb" and self.length == 0
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def write(self, block):
        self.hash.update(block)
        self.length += len(block)
        return len(block)

    def tell(self):
        return self.length


def check(work, stem, port, linter, split_scratch=False):
    need(__debug__, "Enable Python assertions")
    need(1024 < port < 65536 and re.fullmatch("[a-z0-9-]+",stem), "Invalid preview port or name")
    proof, rows, files, local = inventory(work,stem)
    print("Inventory",proof["site"],flush=True)
    outer = work
    receiver = work
    if split_scratch:
        receiver = work/"physical"
        payload.plain(receiver)
        need(receiver.is_dir() and receiver.resolve(strict=True)==receiver and
             not (getattr(receiver.stat(),"st_file_attributes",0) & 0x800),
             "Use a plain, uncompressed directory for the actual consumer")
        # Keep the first archive on the workspace volume and the consumer on the preview volume.
        # The normal single-volume checks below remain in force when that mode is selected.
        outer = ROOT/"tmp"
        payload.plain(outer)
        need(outer.resolve(strict=True) == outer and outer.stat().st_dev != work.stat().st_dev,
             "Split scratch requires two separate volumes")
        measurement = MeasureArchive()
        raw_length = payload.pack(files,rows,measurement)
        free = shutil.disk_usage(outer).free
        restore_free = shutil.disk_usage(work).free
        need(free > measurement.length + 300_000_000, "Insufficient workspace archive space")
        # Reserve at least 800 MB on the receiver volume, plus
        # a per-entry allowance for cluster rounding and the sparse checkout.
        restore_pad = 800_000_000 + 8192 * (len(rows) + 200)
        need(restore_free > measurement.length + proof["site"]["bytes"] + restore_pad,
             "Insufficient preview space for the downloaded copy and restored site")
        proof["scratch"] = dict(split=True,archive_free=free,restore_free=restore_free,
                                archive_reserve=300_000_000,restore_reserve=restore_pad,
                                measured_bytes=measurement.length,measured_tar=raw_length,
                                measured_sha256=measurement.hash.hexdigest())
    else:
        need(shutil.disk_usage(work).free > 2_600_000_000,"Need space for two gzip files and a temporary site")
    with TemporaryDirectory(dir=outer) as tmp:
        folder = Path(tmp)
        archive = folder/proof["package"]
        length = payload.pack(files,rows,archive)
        payload.replay(archive,rows,length)
        proof.update(tar_bytes=length,gzip_bytes=archive.stat().st_size,gzip_sha256=digest(archive))
        if split_scratch:
            need(length == raw_length and proof["gzip_bytes"] == measurement.length and
                 proof["gzip_sha256"] == measurement.hash.hexdigest(), "Repacked archive changed")
        write(folder/"receipt.json",proof)
        local[archive.name] = archive
        print("Replay",length,proof["gzip_bytes"],flush=True)
        if split_scratch:
            need(shutil.disk_usage(outer).free > 300_000_000, "Workspace headroom changed")
        pad = restore_pad if split_scratch else 800_000_000
        need(shutil.disk_usage(work).free > proof["gzip_bytes"]+proof["site"]["bytes"]+pad,
             "Insufficient free space to restore")
        result = check_local.transfer(proof,local,receiver if split_scratch else folder,linter)
        print("Restored",result["read_back"],flush=True)
        result["reader"] = check_site.probe(folder,port)
        assert not result["reader"]["online"]
        print("Clean routes",result["reader"]["checks"],flush=True)
        _, planned = check_site.routes(folder)
        result["other"] = remaining(port,rows,planned)
        print("Additional routes",result["other"],flush=True)
    result["scope"] = ("Local Pages preview with mapped assets. Temporary gzip, loopback transfer, "
                       "full physical restore and local HTTP reads. No final stage, upload or remote check.")
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("stem")
    parser.add_argument("port",type=int)
    parser.add_argument("actionlint",type=Path)
    parser.add_argument("--split-scratch",action="store_true")
    a = parser.parse_args()
    result = check(a.work.resolve(strict=True),a.stem,a.port,a.actionlint.resolve(strict=True),a.split_scratch)
    write(HERE/(a.stem+"-transport.json"),result)
