"""Explicit opt-in streamed checks for the two TinyStories pairs with matching publisher hashes."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parents[2]
FACTS=ROOT/"labs/125-tinystories-audit/facts-v1.json"
PIN="e5c52ee47ba9e74e2d952fa92caa2ad7f11bcc907bf8b57af30c8ce8cc393cfc"
CACHE=ROOT/".references/tinystories-records-20261211/pairs"
REPORT=Path(__file__).with_suffix(".json")
BLOCK=8*1024**2


def digest(data):
    return sha256(data).hexdigest()


def fetch(url,limit):
    sha=sha256()
    parts=[]
    taken=0
    with urlopen(url,timeout=120) as resp:
        assert resp.status==200 and urlsplit(resp.url).scheme=="https"
        host=urlsplit(resp.url).hostname
        while taken<limit:
            size=min(BLOCK,limit-taken)
            raw=resp.read(size)
            assert len(raw)==size
            sha.update(raw)
            parts.append(digest(raw))
            taken+=size
        assert not resp.read(1)
    return dict(url=url,status=200,host=host,at=datetime.now(timezone.utc).isoformat(),
                bytes=taken,sha256=sha.hexdigest(),chunk_sha256=parts)


def audit(online):
    assert digest(FACTS.read_bytes())==PIN
    targets=[r for r in json.loads(FACTS.read_bytes())["models"] if "Layer" in r["repository"]]
    assert len(targets)==4
    rows={}
    results={}
    failures=[]
    if online:
        CACHE.mkdir(parents=True,exist_ok=True)
    else:
        prior=json.loads(REPORT.read_bytes())["checked"]
    for row in targets:
        repo=row["repository"]
        key=repo.split("/")[1]
        api=ROOT/".references/tinystories-primary-v2/models"/key/"api.json"
        model=json.loads(api.read_bytes())
        assert not model["private"] and not model["gated"]
        assert model["id"]==repo and model["sha"]==row["revision"]
        entry,=[item for item in model["siblings"] if item["rfilename"]=="pytorch_model.bin"]
        exp=row["declared_weight_file"]
        assert entry["size"]==exp["bytes"] and entry["lfs"]["sha256"]==exp["sha256"]
        url="https://huggingface.co/"+repo+"/resolve/"+row["revision"]+"/pytorch_model.bin"
        part=CACHE/(key+".json")
        if not online:
            record=prior[repo]
        elif part.exists():
            record=json.loads(part.read_bytes())
        else:
            try:
                record=fetch(url,exp["bytes"])
            except (HTTPError,URLError,TimeoutError,OSError) as e:
                print(key,type(e).__name__,getattr(e,"code",""),flush=True)
                failures.append(key)
                continue
        assert record["url"]==url and record["status"]==200
        assert record["bytes"]==exp["bytes"] and record["sha256"]==exp["sha256"]
        assert len(record["chunk_sha256"])==(record["bytes"]+BLOCK-1)//BLOCK
        if online and not part.exists():
            with part.open("xb") as f:
                f.write(json.dumps(record,indent=2).encode())
        group=record["sha256"]
        rows[repo]=record
        results.setdefault(group,[]).append(repo)
        print(key,record["bytes"],group[:12],len(record["chunk_sha256"]),flush=True)
    if failures:
        raise RuntimeError("Incomplete streams: "+", ".join(failures))
    assert len(results)==2
    for a,b in results.values():
        assert rows[a]["chunk_sha256"]==rows[b]["chunk_sha256"] and rows[a]["url"]!=rows[b]["url"]
    return dict(script=digest(Path(__file__).read_bytes()),facts=PIN,chunk_bytes=BLOCK,checked=rows,
                groups=results,bytes_read=sum(r["bytes"] for r in rows.values()),forward_calls=0)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert sys.argv[1:] in ([],["--stream"])
    online=bool(sys.argv[1:])
    data=(json.dumps(audit(online),indent=2)+"\n").encode()
    if online and not REPORT.exists():
        with REPORT.open("xb") as f:
            f.write(data)
    assert REPORT.read_bytes()==data
    print(digest(data))
