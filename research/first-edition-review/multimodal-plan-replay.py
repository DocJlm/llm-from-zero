"""Run the published CPU commands in a fresh copy of the multimodal supplementary ZIP."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import wave
from zipfile import ZipFile

from multimodal_plan_archive import HERE, ROOT, NAME, MANIFEST
from part17_reader_zip import digest, read, write


def fetch(url):
    with urlopen(url, timeout=60) as stream:
        return stream.read()


def unpack(base, folder):
    prefix = base.rstrip("/") + "/labs/" + NAME + "/"
    raw = fetch(prefix + NAME + ".zip")
    manifest = read(MANIFEST)
    assert sha256(raw).hexdigest() == manifest["sha256"]
    assert fetch(prefix + "SHA256SUMS.txt").decode().split() == [manifest["sha256"], NAME+".zip"]
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(NAME+"/"+n for n in manifest["members"])
        for n, sha in manifest["members"].items():
            file = folder / n
            assert file.resolve().is_relative_to(folder)
            data = z.read(NAME+"/"+n)
            assert sha256(data).hexdigest() == sha
            if n != "START.txt":
                assert data == (ROOT/n).read_bytes()
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
    return manifest["sha256"]


def check_tones(folder):
    signals = folder/"labs/104-audio-inputs/materials/reference-v1"
    segments = {}
    crossings = {}
    for name in ("low_then_high", "high_then_low"):
        with wave.open(str(signals/(name+".wav")), "rb") as file:
            assert (file.getframerate(), file.getnframes(), file.getnchannels(), file.getsampwidth()) == (16000, 32000, 1, 2)
            segments[name] = [file.readframes(16000), file.readframes(16000)]
        counts = []
        for data in segments[name]:
            values = [v for (v,) in struct.iter_unpack("<h", data)]
            counts.append(sum(values[i-1] <= 0 < value for i, value in enumerate(values)))
        crossings[name] = counts
    assert segments["low_then_high"] == segments["high_then_low"][::-1]
    assert crossings == {"low_then_high":[400, 2000], "high_then_low":[2000, 400]}
    return crossings


def replay(base, interpreter):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE":"1", "PYTHONUTF8":"1", "HF_HUB_OFFLINE":"1",
           "TRANSFORMERS_OFFLINE":"1", "CUDA_VISIBLE_DEVICES":"", "OMP_NUM_THREADS":"1", "MKL_NUM_THREADS":"1"}
    with TemporaryDirectory(prefix="multimodal-plans-") as tmp:
        folder = Path(tmp)
        checksum = unpack(base, folder)
        commands = [l.split()[1:] for l in (folder/"START.txt").read_text("utf8").splitlines() if l.startswith("python ")]
        assert len(commands) == 7
        records = []

        def run(args, expected=0):
            result = subprocess.run([interpreter, *args], cwd=folder, env=env, capture_output=True, timeout=180)
            assert (result.returncode == 0) == (expected == 0), (args, result.stderr.decode("utf8", "replace")[-1800:])
            records.append(dict(args=args, exit=result.returncode, stdout_sha256=sha256(result.stdout).hexdigest(),
                                stderr_sha256=sha256(result.stderr).hexdigest()))
            return result

        for command in commands:
            output = run(command)
            if any(arg.endswith("/check_selection_schedule.py") for arg in command):
                exercise = json.loads(output.stdout)
                assert exercise["model_runs"] == 0 and len(exercise["cases"]) == 10
                assert {c["case"] for c in exercise["cases"] if c["accepted"]} == {"all_steps", "reverse_order"}
        v = folder/"labs/112-video-generation/results/my-c-plan"
        video = read(v/"report.json")
        rows = [json.loads(line) for line in (v/"requests.jsonl").read_text("utf8").splitlines()]
        assert len({r["job_id"] for r in rows}) == len(rows) == 96
        assert video["original_inputs"] == 4 and video["prepared_inputs"] == 8 and not video["model_runs"]
        assert all(r["status"] == "not_started" and not r["attempts"] for r in rows)
        m = folder/"labs/113-unified-multimodal"
        checks = read(m/"results/my-data-check/report.json")
        assert checks["passed"] and len(checks["groups"]) == 7 and all(g["passed"] for g in checks["groups"])
        jobs = read(m/"results/my-b-plan/plan.json")
        assert jobs["jobs"] == 12 and not jobs["execution_started"]
        assert digest(m/"results/my-b-plan/jobs.jsonl") == jobs["jobs_sha256"]
        c = m/"results/my-c-plan"
        plan = read(c/"manifest.json")
        assert plan["stage_counts"] == {"preflight":6, "main":1440} and plan["model_jobs_executed"] == 0
        assert digest(c/"requests.jsonl") == plan["requests_sha256"]
        assert plan == read(ROOT/"labs/113-unified-multimodal/results/c-plan-v1/manifest.json")
        locators = folder/"labs/114-multimodal-evidence/results"
        catalog = read(locators/"bundle-v1/catalog.json")
        checked = read(locators/"my-locator-check/report.json")
        assert len(catalog["assets"]) == 4 and len(catalog["views"]) == 10
        assert checked["passed"] and checked["count"] == 49 and all(x["passed"] for x in checked["checks"])
        assert digest(locators/"bundle-v1/catalog.json") == digest(ROOT/"labs/114-multimodal-evidence/results/bundle-v1/catalog.json")
        fixture = "multimodal-selection-cases.py"
        (folder/fixture).write_bytes((HERE/fixture).read_bytes())
        selection = json.loads(run(["-X", "utf8", fixture]).stdout)
        assert len(selection["wins"]) == 4 and len(selection["rejected_incomplete"]) == 3
        # Exercise both remaining CLIs with genuinely absent inputs. A success here would be a false report.
        (folder/"empty").mkdir()
        run(["-X", "utf8", "labs/113-unified-multimodal/b_select_complete_v2.py",
             "--runs", "empty", "--output", "missing-validation"], expected=1)
        run(["-X", "utf8", "labs/113-unified-multimodal/c_runtime_v2.py", "audit", "--source-dir", "empty",
             "--model-dir", "empty", "--output", "missing-assets"], expected=1)
        assert "FileNotFoundError" in read(folder/"missing-validation/failure.json")["error"]
        failure = read(folder/"missing-assets/failure.json")
        assert "FileNotFoundError" in failure["error"] and failure["complete_model_run"] is False
        assert not (folder/"missing-validation/selection.json").exists() and not (folder/"missing-assets/audit.json").exists()
        versions = json.loads(run(["-c", "import sys,json,torch,numpy,PIL;print(json.dumps([sys.version.split()[0],torch.__version__,numpy.__version__,PIL.__version__]))"]).stdout)
        return dict(site=base, archive_sha256=checksum, python_torch_numpy_pillow=versions, commands=records,
                    video_requests=len(rows), video_routes=video["route_counts"], data_checks=len(checks["groups"]),
                    planned_training_jobs=jobs["jobs"], c_request_counts=plan["stage_counts"], c_manifest_sha256=digest(c/"manifest.json"),
                    assets=len(catalog["assets"]), views=len(catalog["views"]), locator_checks=checked["count"],
                    locator_catalog_sha256=checked["input_catalog_sha256"], model_jobs_executed=0,
                    upward_crossings_per_second=check_tones(folder),
                    analytic_selection=selection, selection_fixture_sha256=digest(folder/fixture),
                    missing_validation_rejected=True, missing_model_assets_rejected=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site")
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--python", type=Path, default=Path(sys.executable))
    args = parser.parse_args()
    report = replay(args.site, args.python.resolve(strict=True))
    write(args.receipt, report)
    print(report["video_requests"], report["data_checks"], report["planned_training_jobs"],
          report["c_request_counts"], report["views"], report["locator_checks"])
