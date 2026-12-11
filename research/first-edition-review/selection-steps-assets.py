"""Check every tracked public file against the build commit and recheck both complete site trees."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
from importlib import import_module
from pathlib import Path
import subprocess
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, read, write

PREFIX = "selection-steps"
IMAGE = "labs/154-star-surface/interactive/images/baked_lighting/view-09-light-3.png"
trees = import_module("joint-evidence-stage")


def git_blob(path):
    size = path.stat().st_size
    h = sha1(f"blob {size}\0".encode())
    with path.open("rb") as stream:
        for part in iter(lambda:stream.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def audit(folder, prefix=PREFIX, ports=(4288,4289)):
    before = read(HERE/(prefix+"-normal-tree.json"))
    stamp = read(HERE/(prefix+"-stage.json"))
    assert before["commit"] == stamp["regular"]
    manifest = read(folder/"manifest.json")
    regular = folder.parent/"normal"
    assert trees.tree(regular) == before["tree"]
    assert trees.identify(folder) == stamp["trees"]
    entries = subprocess.check_output(["git","ls-tree","-r","-z",stamp["regular"]+":docs/public"],cwd=ROOT).split(b"\0")
    assets = {r["path"]:r["name"] for r in manifest["release"]}
    history = {r["path"] for r in manifest["historicalOnly"]}
    counts = Counter()
    for entry in entries:
        if not entry:
            continue
        info, raw = entry.split(b"\t",1)
        mode, kind, oid = info.decode().split()
        assert kind=="blob" and mode in ("100644","100755")
        name = raw.decode()
        assert git_blob(regular/name)==oid, name
        counts["normal"] += 1
        staged = folder/"pages"/name
        if name in history:
            assert not staged.exists(), name
            counts["historical_only"] += 1
        elif name in assets:
            assert not staged.exists() and git_blob(folder/"release"/assets[name])==oid, name
            counts["release"] += 1
        else:
            assert git_blob(staged)==oid, name
            counts["pages"] += 1
    assert counts["release"]==len(assets) and counts["historical_only"]==len(history)
    expected = (ROOT/"docs/public"/IMAGE).read_bytes()
    for port in ports:
        with urlopen(f"http://127.0.0.1:{port}/llm-from-zero/"+IMAGE,timeout=45) as r:
            assert r.status==200 and r.read()==expected
    return dict(commit=stamp["regular"], public_files=dict(counts), normal_tree=before["tree"], staged_trees=stamp["trees"],
                recovered_image=dict(path=IMAGE, bytes=len(expected), sha256=sha256(expected).hexdigest(),
                                     http_ports=list(ports)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["normal","all"])
    parser.add_argument("directory",type=Path)
    parser.add_argument("--prefix",default=PREFIX)
    parser.add_argument("--ports",nargs=2,type=int,default=[4288,4289])
    args = parser.parse_args()
    if args.mode=="normal":
        record = dict(commit=read(HERE/(args.prefix+"-build.json"))["commit"],tree=trees.tree(args.directory))
        write(HERE/(args.prefix+"-normal-tree.json"),record)
        print(record)
    else:
        record = audit(args.directory,args.prefix,args.ports)
        write(HERE/(args.prefix+"-assets.json"),record)
        print(record["public_files"], record["recovered_image"])
