"""Prepare the pinned upstream files for the optional Lab100/101 reader routes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT/"research/manifests"
QWEN = ROOT/".references/multimodal-resolution/qwen2-vl-code-v1/model"
LLAVA = ROOT/".references/part16-connectors/llava"


def records(route):
    qwen = json.loads((MANIFEST/"multimodal-resolution-qwen2-vl-code-v1.json").read_bytes())
    llava = json.loads((ROOT/"labs/100-visual-language-connectors/real-model-spec.json").read_bytes())
    if route.startswith("llava"):
        for r in llava["files"]:
            small = r["provenance"] == "locally_verified_small_file"
            if small or (route == "llava-projector" and r["name"] == "model-00001-of-00003.safetensors"):
                url = f"https://huggingface.co/{llava['repository']}/resolve/{llava['revision']}/{r['name']}"
                yield LLAVA/r["name"], url, r["bytes"], r["sha256"]
    if route.startswith("qwen"):
        for r in qwen["model_files"]:
            yield QWEN/r["name"], r["url"], r["identity"]["bytes"], r["identity"]["sha256"]
        if route == "qwen-generate":
            for i, size, digest in [
                (1,3988609112,"994ac2b03f97de8bc647d0fe5eba2e4b632b3e28dc03574c29bdfc36cf47e1b9"),
                (2,429441656,"92540d8353c8d226a589a3b179bdb33851c970ee2cc2ac7ba035f79425e7b833")
            ]:
                name = f"model-{i:05d}-of-00002.safetensors"
                url = f"https://huggingface.co/{qwen['model']}/resolve/{qwen['model_revision']}/{name}"
                yield QWEN/name, url, size, digest
    if route == "internvl-geometry":
        manifest = json.loads((MANIFEST/"multimodal-resolution-internvl15-code-v1.json").read_bytes())
        for r in manifest["records"]:
            identity = r["identity"]
            path = ROOT/identity["path"]
            if path.name in ("README.md","modeling_internvl_chat.py"):
                yield path, r["url"], identity["bytes"], identity["sha256"]


def check(path, size, digest):
    if path.stat().st_size != size:
        raise ValueError(f"Size mismatch for {path}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path}")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("route",choices=["llava-input","llava-projector","qwen-input","qwen-generate","internvl-geometry"])
    p.add_argument("--fetch",action="store_true",help="Download missing files. By default only verify local copies.")
    args=p.parse_args()
    for path,url,size,digest in records(args.route):
        if path.exists() or not args.fetch:
            check(path,size,digest)
        else:
            path.parent.mkdir(exist_ok=True,parents=True)
            with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
                temp=Path(tmp.name)
            try:
                with urlopen(url,timeout=120) as response, temp.open("wb") as out:
                    shutil.copyfileobj(response,out)
                check(temp,size,digest)
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        print(path.relative_to(ROOT),size)
