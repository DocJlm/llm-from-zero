"""Fetch only the pinned Lab108 assets or Windows CPython 3.12 CPU wheels, verifying before publication."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import urllib.request

from c_assets import digest

ROOT=Path(__file__).resolve().parents[2]


def fetch(item,directory):
    target=directory/item["file"]
    if target.is_file():
        if target.stat().st_size==item["bytes"] and digest(target)==item["sha256"]:return "verified"
        raise ValueError("Different file already exists: "+str(target))
    target.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=target.parent,suffix=".partial",delete=False) as tmp:
        partial=Path(tmp.name)
    try:
        with urllib.request.urlopen(item["url"],timeout=90) as response,partial.open("wb") as out:
            h=hashlib.sha256()
            while chunk:=response.read(1<<20):
                out.write(chunk)
                h.update(chunk)
        if partial.stat().st_size!=item["bytes"] or h.hexdigest()!=item["sha256"]:
            raise ValueError("Download identity mismatch: "+item["file"])
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return "downloaded"


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--group",required=True,choices=("inputs","wheels"))
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    manifest=ROOT/"research/first-edition-review"/f"part16-c-{a.group}.json"
    for record in json.loads(manifest.read_bytes()):
        print(record["file"],fetch(record,a.out),flush=True)
