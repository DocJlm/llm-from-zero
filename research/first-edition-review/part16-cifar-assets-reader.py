"""Re-run the downloaded C asset verifier and cross-check its inventories with independent readers."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile

import numpy as np
from safetensors import safe_open


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(args):
    here = Path(__file__).resolve().parent
    manifest = json.loads((here/"part16-cifar-assets-bundle.json").read_bytes())
    assert sha(args.archive.read_bytes()) == manifest["sha256"]
    with tempfile.TemporaryDirectory(prefix="llm0-cifar-reader-") as temp:
        root = Path(temp)
        with ZipFile(args.archive) as z:
            prefix = "cifar-diffusion-assets/"
            assert sorted(z.namelist()) == sorted(prefix+k for k in manifest["members"])
            for member, expected in manifest["members"].items():
                buf = z.read(prefix+member)
                assert sha(buf) == expected
                file = (root/member).resolve()
                assert file.is_relative_to(root)
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(buf)
        subprocess.run([sys.executable, "-B", "-X", "utf8", "labs/108-image-diffusion/c_assets.py",
                        "--weights", str(args.weights.resolve()), "--cifar", str(args.cifar.resolve()),
                        "--out", "my-assets"], cwd=root, check=True)
        original = root/"research/first-edition-review/part16-c-assets"
        actual = root/"my-assets"
        assert sorted(p.name for p in actual.iterdir()) == sorted(p.name for p in original.iterdir())
        for p in actual.iterdir():
            other = original/p.name
            if p.suffix == ".gz":
                assert gzip.decompress(p.read_bytes()) == gzip.decompress(other.read_bytes())
            else:
                assert p.read_bytes() == other.read_bytes()
        weights = json.loads((actual/"weights.json").read_bytes())
        with safe_open(str(args.weights), framework="np") as f:
            assert set(f.keys()) == {r["source"] for r in weights["headers_and_payloads"]}
            for r in weights["headers_and_payloads"]:
                values = f.get_tensor(r["source"])
                assert values.dtype == np.float32 and list(values.shape) == r["shape"]
                assert sha(values.tobytes()) == r["sha256"] and np.isfinite(values).all()
        rows = [json.loads(s) for s in gzip.decompress((actual/"rows.jsonl.gz").read_bytes()).splitlines()]
        by_id = {r["id"]:r for r in rows}
        assert len(rows) == len(by_id) == len({r["pixel_sha256"] for r in rows}) == 60000
        counts = Counter()
        with tarfile.open(args.cifar, "r|gz") as tar:
            for member in tar:
                if not member.name.endswith(".bin"):
                    continue
                batch = Path(member.name).name
                images = np.frombuffer(tar.extractfile(member).read(), dtype=np.uint8).reshape(10000,3073)
                for i,row in enumerate(images):
                    stored = by_id.pop(f"{batch}:{i:05d}")
                    pixel = sha(row[1:].reshape(3,32,32).tobytes())
                    assert stored["pixel_sha256"] == pixel and stored["label"] == int(row[0])
                    h = hashlib.sha256(("Lab108-C-split-v1/"+pixel).encode()).hexdigest()
                    split = "test" if batch.startswith("test") else ("train" if int(h,16)%10 else "dev")
                    assert stored["split"] == split
                    counts[split] += 1
        assert not by_id
    return dict(archive_sha256=manifest["sha256"], members=len(manifest["members"]), rechecked_tensors=weights["tensors"],
                finite_float32_parameters=weights["parameters"], reidentified_rows=len(rows), verified_split=dict(counts),
                index_and_inventories_reproduced=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "weights", "cifar", "out"):
        parser.add_argument("--"+name, required=True, type=Path)
    args=parser.parse_args()
    result=verify(args)
    args.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
