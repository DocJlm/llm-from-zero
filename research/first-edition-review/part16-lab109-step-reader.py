"""Replay the paired-score download and regenerate new 64-step samples with its companion weights."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
LAB = Path("labs/109-latent-image-generation")
REVIEW = Path("research/first-edition-review")
REC = REVIEW / "part16-conditional-diffusion"


def read(path):
    return json.loads(path.read_bytes())


def unpack(path, manifest_path, dest):
    manifest = read(manifest_path)
    assert sha256(path.read_bytes()).hexdigest() == manifest["sha256"]
    with ZipFile(path) as archive:
        prefix = path.stem + "/"
        assert sorted(archive.namelist()) == sorted(prefix + name for name in manifest["members"])
        for name, digest in manifest["members"].items():
            target = (dest / name).resolve()
            assert target.is_relative_to(dest)
            member = archive.read(prefix + name)
            assert sha256(member).hexdigest() == digest
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(member)
    return dict(sha256=manifest["sha256"], members=len(manifest["members"]))


def run_from(root, script, *args):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(script), *map(str,args)], cwd=root, env=env, check=True)


def verify(downloads):
    with TemporaryDirectory(prefix="llm0-step-reader-") as tmp:
        study, base = (Path(tmp) / name for name in ("study", "base"))
        paired_archive = unpack(downloads / "ddim-step-pairs.zip", HERE / "part16-lab109-step-bundle.json", study)
        base_archive = unpack(downloads / "conditional-ddim.zip", HERE / "part16-lab109-sample-bundle.json", base)
        run_from(study, REVIEW / "part16-lab109-sample-steps.py", "--out", "my-steps.json")
        report = read(study / "my-steps.json")
        assert (study / "my-steps.json").read_bytes() == (study / REC / "sample-steps.json").read_bytes()
        assert report["jobs"] == 32 and report["paired_slots"] == 49152 and report["output_slots"] == 98304
        factorial = next(x for x in report["factorial"] if x["route"] == "VQ" and x["sampling_seed"] == 22)
        assert factorial["metrics"]["nearest_condition"]["difference_of_step_gains"] == 35
        assert factorial["metrics"]["matched"]["difference_of_step_gains"] == -1
        matched = []
        for scale, steps in ((1,16),(1,64),(3,16),(3,64)):
            folder = study / REC / "samples" / f"S-VQ-101-n{steps}-s{scale}-r22"
            matched.append([json.loads(s)["matched"] for p in sorted(folder.glob("c*/slots.jsonl")) for s in p.read_bytes().splitlines()])
        changed = {i:(d-c)-(b-a) for i,(a,b,c,d) in enumerate(zip(*matched, strict=True)) if (d-c) != (b-a)}
        assert changed == {2210:-1, 2950:-1, 3056:1}
        good = next(p for p in report["pairs"] if (p["route"],p["guidance"],p["sampling_seed"]) == ("VQ",1,22))
        assert good["transitions"]["matched"] == dict(neither=3070, gained=1, lost=0, both=1)
        assert good["deliberately_shifted_match_control"] == dict(neither=3069, gained=2, lost=1, both=0)
        point = read(study / REC / "step-example.json")
        with np.load(study / REC / "step-example.npz") as arrays:
            target = arrays["reference_uint8"].astype(np.float64) / 255
            rgb = (arrays["images_chw"].astype(np.float64).transpose(0,2,3,1) + 1) / 2
            rmse = np.sqrt(np.square(rgb - target).mean(axis=(1,2,3)))
        assert rmse[0] > point["radius"] >= rmse[1]
        np.testing.assert_allclose(rmse, [r["distance"] for r in point["scored_rows"]], atol=1e-12, rtol=0)
        common = ["--diffusion", REC, "--first-stage", REVIEW / "part16-first-stage"]
        prefixes = 0
        for pair in report["pairs"]:
            if (pair["guidance"], pair["sampling_seed"]) == (1, 11):
                continue
            job = pair["jobs"][1]
            prefix = Path("prefix") / job
            run_from(base, LAB / "b_conditional_sample.py", "--job", job, *common, "--out", prefix, "--stop-after-conditions", 1)
            prior = study / REC / "samples" / job
            assert read(base / prefix / "c0s0p0/receipt.json") == read(prior / "c0s0p0/receipt.json")
            with np.load(study / REC / "sample-galleries" / (job+".npz")) as stored, np.load(base / prefix / "c0s0p0/outputs.npz") as fresh:
                assert np.array_equal(stored["first_four"][0], fresh["image"][:4])
            prefixes += 1
        assert prefixes == 12
        job = "S-VQ-101-n64-s1-r22"
        full = Path("my-samples") / job
        run_from(base, LAB / "b_conditional_sample.py", "--job", job, *common, "--out", full, "--resume-from", Path("prefix") / job)
        run_from(base, REVIEW / "part16-lab109-sample-check.py", "--job", job, *common, "--samples", full.parent, "--out", "my-vq-check.json")
        original = read(study / REC / "samples" / job / "report.json")
        replay = read(base / full / "report.json")
        for key in ("shards", "condition_results", "completed", "finite", "bounded", "accepted", "matched", "completed_branch_example_evals"):
            assert original[key] == replay[key], key
        with np.load(base / full / "c2s0p1/outputs.npz") as output, np.load(study / REC / "step-example.npz") as example:
            assert np.array_equal(output["image"][2210 % 128], example["images_chw"][1])
        checked = read(base / "my-vq-check.json")
        assert checked["slots"] == checked["decoder_images_checked"] == 3072 and checked["midpoint_reloaded"]
        return dict(paired_archive=paired_archive, base_archive=base_archive, recounted_scores=report["output_slots"],
                    step_pairs=report["paired_slots"], prefix_jobs=prefixes, fresh_prefix_images=128*prefixes,
                    additional_resumed_images=2944, total_fresh_images=128*prefixes+2944,
                    full_job=job, full_job_accepted=checked["accepted"], full_job_matched=checked["matched"],
                    factorial_vq_strict_nonzero_slots=changed,
                    worked_example_fp32_reproduced=True, worked_example_rmse=rmse.tolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    proof = verify(args.downloads)
    args.out.write_bytes((json.dumps(proof, indent=2)+"\n").encode())
    print(proof)
