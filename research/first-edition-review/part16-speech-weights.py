"""Fetch or verify the pinned speech checkpoint files without loading a model."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]


def verify(p,size,digest):
    if p.stat().st_size!=size:raise ValueError("Size mismatch: "+str(p))
    with p.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:raise ValueError("SHA-256 mismatch: "+str(p))


def main(kind,directory,fetch):
    if kind=="whisper":
        p=ROOT/"labs/105-speech-recognition/model-plan-v1.json"
        m=json.loads(p.read_bytes())["model"]
        entries=[dict(name="tiny.pt",url=m["weights_url"],bytes=m["observed_HEAD_content_length"],sha256=m["expected_sha256"])]
    else:
        p=ROOT/"research/manifests/part16-wav2vec-960h.json"
        entries=json.loads(p.read_bytes())["files"]
    for e in entries:
        dest=directory/e["name"]
        if fetch and not dest.exists():
            directory.mkdir(parents=True,exist_ok=True)
            with NamedTemporaryFile(dir=directory,delete=False) as f:tmp=Path(f.name)
            try:
                with urlopen(e["url"],timeout=120) as response,tmp.open("wb") as f:shutil.copyfileobj(response,f)
                verify(tmp,e["bytes"],e["sha256"])
                tmp.replace(dest)
            finally:tmp.unlink(missing_ok=True)
        else:verify(dest,e["bytes"],e["sha256"])
        print(e["name"],e["bytes"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["whisper","wav2vec"])
    p.add_argument("directory",type=Path)
    p.add_argument("--fetch",action="store_true")
    a=p.parse_args()
    main(a.kind,a.directory,a.fetch)
