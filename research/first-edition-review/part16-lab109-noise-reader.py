"""Independently extract the production ZIP and reconstruct the 96 denoising cells."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def verify(archive):
    manifest = read(HERE / "part16-lab109-noise-bundle.json")
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert checksum == manifest["sha256"]
    verified = {}
    with TemporaryDirectory(prefix="llm0-denoising-de-") as temp:
        root = Path(temp)
        prefix = "denoising-diagnostics/"
        with ZipFile(archive) as z:
            assert sorted(z.namelist()) == sorted(prefix + n for n in manifest["members"])
            for name, sha in manifest["members"].items():
                path = (root / name).resolve()
                assert path.is_relative_to(root)
                value = z.read(prefix + name)
                assert hashlib.sha256(value).hexdigest() == sha
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(value)
        lab = Path("labs/109-latent-image-generation")
        rec = Path("research/first-edition-review/part16-conditional-diffusion")
        first = rec.parent/"part16-first-stage"
        for route in ("PIX", "AE", "KL", "VQ"):
            name = f"DE-{route}-101"
            out = Path("my-evaluation")/name
            subprocess.run([sys.executable,"-B","-X","utf8",str(lab/"b_denoising_measure.py"),"--job",name,
                            "--gates",str(rec/"gates"),"--train",str(rec/"train"),"--first-stage",str(first),
                            "--out",str(out)],cwd=root,check=True)
            original = read(root/rec/"evaluation"/name/"report.json")
            actual = read(root/out/"report.json")
            assert actual == original
            proof = root / ("checked-" + route + ".json")
            subprocess.run([sys.executable,"-B","-X","utf8",str(rec.parent/"part16-lab109-noise-check.py"),
                            "--route",route,"--record",str(rec),"--first-stage",str(first),"--evaluation",str(out.parent),
                            "--out",str(proof)],cwd=root,check=True)
            assert read(proof) == read(root/rec/"evaluation"/name/"recheck.json")
            if route == "KL":
                subprocess.run([sys.executable,"-B",str(lab/"b_noise_input_baseline.py"),
                                "--evaluation",str(out),"--first-stage",str(first),"--out","my-copy-input.json"],
                               cwd=root,check=True)
                assert read(root/"my-copy-input.json") == read(root/rec/"kl-dev-copy-input.json")
            verified[route] = dict(time_split_cells=sum(len(g["by_time"]) for g in actual["results"].values()),
                                   prediction_images=read(proof)["verified_prediction_images"],
                                   matched_per_image_scores=read(proof)["verified_per_image_errors_including_zero"])
    return dict(members=len(manifest["members"]),archive_sha256=checksum,routes=verified,optimizer_updates=0)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=verify(a.archive)
    a.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
