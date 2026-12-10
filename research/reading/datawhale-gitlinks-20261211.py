"""Check the fixed Datawhale trees for gitlinks that are outside ordinary blob manifests."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[2]
MANIFESTS=ROOT/"research/manifests"
CACHE=ROOT/".references/datawhale-gitlinks-20261211"


def check(file):
    manifest=json.loads(file.read_bytes())
    repo,revision=manifest["repository"],manifest["commit"]
    if not repo.startswith("datawhalechina/"):
        raise ValueError(repo)
    cache=CACHE/(file.stem+"-"+revision+".json")
    url=f"https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1"
    if not cache.is_file():
        with urlopen(Request(url,headers={"User-Agent":"Book-Source-Review"}),timeout=75) as response:
            raw=response.read()
        tree=json.loads(raw)
        assert not tree["truncated"]
        cache.write_bytes(raw)
    raw=cache.read_bytes()
    tree=json.loads(raw)
    assert not tree["truncated"] and tree["sha"]==revision,(repo,tree.get("sha"))
    blobs={r["path"]:r["sha"] for r in tree["tree"] if r["type"]=="blob"}
    saved={r["path"]:r["blob_sha"] for r in manifest["files"]}
    assert all(blobs.get(path)==digest for path,digest in saved.items()),repo
    links=[{k:r[k] for k in ("path","sha","mode","type")} for r in tree["tree"] if r["mode"]=="160000" or r["type"]=="commit"]
    return dict(repo=repo,revision=revision,manifest_sha256=sha256(file.read_bytes()).hexdigest(),
                source=url,tree_response_sha256=sha256(raw).hexdigest(),git_blobs=len(blobs),
                manifest_blobs=len(saved),blob_paths_outside_manifest=sorted(blobs.keys()-saved.keys()),
                gitmodules=".gitmodules" in blobs,gitlinks=links)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    CACHE.mkdir(parents=True,exist_ok=True)
    files=sorted(MANIFESTS.glob("datawhalechina--*.json"))
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(check,files))
    report=dict(repositories=len(rows),gitlinks=sum(len(r["gitlinks"]) for r in rows),sources=rows)
    (MANIFESTS/"datawhale-gitlinks-20261211.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["repositories"],report["gitlinks"],[(r["repo"],r["gitlinks"]) for r in rows if r["gitlinks"]])
