"""Fetch or verify the fixed Kokoro CPU assets and frontend sources for Lab106."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"research/manifests/part16-kokoro-fixed.json"


def verify(path,entry):
    if path.stat().st_size!=entry["bytes"]:
        raise ValueError("Size mismatch: "+entry["name"])
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=entry["sha256"]:
            raise ValueError("SHA-256 mismatch: "+entry["name"])


def prepare(directory,fetch=False):
    spec=json.loads(MANIFEST.read_bytes())
    for entry in spec["files"]:
        path=directory/entry["name"]
        if fetch and not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            with NamedTemporaryFile(dir=path.parent,delete=False) as stream:tmp=Path(stream.name)
            try:
                with urlopen(entry["url"],timeout=180) as response,tmp.open("wb") as stream:
                    shutil.copyfileobj(response,stream)
                verify(tmp,entry)
                tmp.replace(path)
            finally:tmp.unlink(missing_ok=True)
        else:verify(path,entry)
    return spec


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--fetch",action="store_true")
    args=p.parse_args()
    print(len(prepare(args.directory,args.fetch)["files"]),"files verified")
