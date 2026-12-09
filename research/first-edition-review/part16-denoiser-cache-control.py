"""Keep training rows fixed and deliberately substitute a cache from a different training seed."""
import json
import math
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FIRST = HERE / "part16-first-stage"
sys.path.insert(0, str(HERE.parents[1] / "labs/109-latent-image-generation"))
from b_diffusion_train import load_inputs
from b_first_train import MATERIAL, digest, read

SEEDS = (101, 202, 303)


def verify():
    labels = [json.loads(s) for s in (MATERIAL / "train.jsonl").read_bytes().splitlines()]
    alpha = math.prod(1 - (.0001 + .0999 * k / 255) for k in range(256))
    material = digest(MATERIAL / "report.json")
    valid = []
    mismatches = []
    for route in ("AE", "KL", "VQ"):
        for seed in SEEDS:
            job = f"X-{route}-{seed}"
            checkpoint = f"AT-{route}-{seed}"
            source = FIRST / "evaluation" / job
            source_hash = digest(source / "latents.npz")
            with TemporaryDirectory(prefix="llm0-cache-control-") as tmp:
                root = Path(tmp)
                cache = root / "evaluation" / job
                train = root / "train" / checkpoint
                train.mkdir(parents=True)
                for name in ("report.json", "step-3000.pt"):
                    shutil.copyfile(FIRST / "train" / checkpoint / name, train / name)
                shutil.copytree(source, cache)
                data, _, binding = load_inputs(route, seed, root, labels, alpha, material)
                assert tuple(data.shape) == (216, 4, 8, 8) and binding["cache_sha256"] == source_hash
                valid.append(dict(job=job, cache_sha256=source_hash, rows_sha256=binding["row_sha256"]))
                for donor in SEEDS:
                    if donor == seed:
                        continue
                    other = FIRST / "evaluation" / f"X-{route}-{donor}"
                    assert read(other / "rows.json") == read(cache / "rows.json")
                    shutil.copyfile(other / "latents.npz", cache / "latents.npz")
                    different = digest(cache / "latents.npz")
                    assert different != source_hash
                    try:
                        load_inputs(route, seed, root, labels, alpha, material)
                    except ValueError as error:
                        assert str(error) == "Cache and final first-stage weights do not match their receipts"
                        mismatches.append(dict(requested=job, supplied=other.name, cache_sha256=different, rejected=str(error)))
                    else:
                        raise AssertionError(f"{job} accepted {other.name}")
            assert digest(source / "latents.npz") == source_hash
    assert len(valid) == 9 and len(mismatches) == 18
    assert len({r["rows_sha256"] for r in valid}) == 1
    return dict(input_loader_sha256=digest(HERE.parents[1] / "labs/109-latent-image-generation/b_diffusion_train.py"),
                accepted_originals=valid, rejected_substitutions=mismatches, optimizer_updates=0)


if __name__ == "__main__":
    receipt = verify()
    dest = HERE / "part16-conditional-diffusion/cache-control.json"
    dest.write_bytes((json.dumps(receipt, indent=2) + "\n").encode())
    print(len(receipt["accepted_originals"]), "accepted,", len(receipt["rejected_substitutions"]), "rejected")
