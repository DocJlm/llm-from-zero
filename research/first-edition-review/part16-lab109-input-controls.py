"""Confirm that shape-compatible checkpoints and self-consistently reordered labels are rejected."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"
REC = HERE / "part16-conditional-diffusion"
FIRST = HERE / "part16-first-stage"


def reject(route, first, out, expected, *extra):
    result = subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"b_diffusion_train.py"),
                             "--job","R-"+route+"-diff","--gates",str(REC/"gates"),"--first-stage",str(first),
                             "--out",str(out),*map(str,extra)],capture_output=True,check=False)
    message = result.stderr.decode("utf8","replace").splitlines()[-1]
    assert result.returncode != 0 and message == "ValueError: " + expected and not out.exists(), message
    return dict(route=route, exit=result.returncode, error=message, created_output=False)


def main():
    with TemporaryDirectory(prefix="lab109-input-control-") as scratch:
        temp = Path(scratch)
        swapped_model = reject("VQ", FIRST, temp/"wrong-route", "Checkpoint job, environment, code or input identity mismatch",
                               "--resume", REC/"recovery/R-AE-diff/prefix/step-0007.pt")
        alternate = temp / "first-stage"
        cache = alternate / "evaluation/X-KL-101"
        train = alternate / "train/AT-KL-101"
        shutil.copytree(FIRST/"evaluation/X-KL-101",cache)
        train.mkdir(parents=True)
        for name in ("report.json", "step-3000.pt"):
            shutil.copyfile(FIRST/"train/AT-KL-101"/name,train/name)
        path = cache / "rows.json"
        rows = json.loads(path.read_bytes())
        ids = [row["id"] for row in rows[:2]]
        rows[0], rows[1] = rows[1], rows[0]
        rows[0]["row"], rows[1]["row"] = 0, 1
        path.write_bytes((json.dumps(rows,indent=2)+"\n").encode())
        report = json.loads((cache/"report.json").read_bytes())
        report["result"]["rows_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        (cache/"report.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
        swapped_rows = reject("KL",alternate,temp/"wrong-rows","Cache row order differs from frozen training labels")
    proof = dict(ae_checkpoint_in_vq=swapped_model, changed_first_two_row_ids=ids, reordered_kl_cache=swapped_rows,
                 updated_test_copy_row_digest=True, optimizer_updates=0)
    (REC/"input-rejection.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
    print(proof)


if __name__ == "__main__":
    main()
