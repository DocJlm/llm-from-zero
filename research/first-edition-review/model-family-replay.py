"""Run the commands printed in the downloaded START.txt and compare their saved outputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from model_family_archive import MANIFEST, NAME, REFERENCE, ROOT, example_args, read
from part17_reader_zip import write


def fingerprint(data):
    return sha256(data).hexdigest()


def fetch(url):
    with urlopen(url, timeout=60) as response:
        return response.read()


def check_package(data):
    manifest = read(MANIFEST)
    assert fingerprint(data) == manifest["sha256"] and len(data) == manifest["bytes"]
    with ZipFile(BytesIO(data)) as archive:
        entries = manifest["members"]
        assert sorted(archive.namelist()) == sorted(f"{NAME}/{path}" for path in entries)
        contents = {}
        for path, expected in entries.items():
            item = archive.read(f"{NAME}/{path}")
            assert fingerprint(item) == expected
            if path != "START.txt":
                assert (ROOT / path).resolve().is_relative_to(ROOT)
                assert item == (ROOT / path).read_bytes(), path
            contents[path] = item
    folder = "labs/24-qwen3/"
    configs = json.loads(contents[folder + "sources.json"])["configs"]
    licenses = json.loads(contents[folder + "license-sources.json"])["sources"]
    assert len(configs) == len(licenses) == len({c["model"] for c in configs}) == 8
    for config, license in zip(configs, licenses, strict=True):
        assert all(config[k] == license[k] for k in ("model", "commit", "repository"))
        assert fingerprint(contents[folder + config["file"]]) == config["sha256"]
        notice = contents[folder + license["local_license"]]
        assert fingerprint(notice) == license["sha256"] and b"Copyright 2024 Alibaba Cloud" in notice
    return contents


def replay(base, cpu, plain):
    prefix = base.rstrip("/") + "/labs/" + NAME + "/"
    archive = fetch(prefix + NAME + ".zip")
    checksum = fetch(prefix + "SHA256SUMS.txt").decode().split()
    assert checksum == [fingerprint(archive), NAME + ".zip"]
    contents = check_package(archive)
    reference = read(REFERENCE)
    guide = contents["START.txt"].decode().splitlines()
    environment = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1",
                   "TRANSFORMERS_OFFLINE": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
                   "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1"}
    version_probe = ("import json,numpy,sys,torch;print(json.dumps(dict(python=sys.version.split()[0],"
                     "numpy=numpy.__version__,torch=torch.__version__,cuda=torch.version.cuda)))")
    versions = json.loads(subprocess.check_output([cpu, "-c", version_probe], env=environment))
    assert versions == reference["versions"]
    plain_probe = "import json,sys,importlib.metadata as m;print(json.dumps([sys.version.split()[0],[p.name for p in m.distributions()]]))"
    plain_version = json.loads(subprocess.check_output([plain, "-c", plain_probe], env=environment))
    assert plain_version == reference["stdlib_environment"]

    def exercise(row):
        args = example_args(row)
        output = args[-1]
        interpreter = plain if row["stdlib_only"] else cpu
        commands = [args]
        if row["check"]:
            commands.append(row["check"]["args"])
        if row["verify_saved"]:
            commands.append([row["verify_saved"]["args"][0], output + "/report.json"])
        with TemporaryDirectory(prefix=f"family-lab{row['lab']}-") as scratch:
            root = Path(scratch)
            for path, item in contents.items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(item)
            invocations = []
            for argv in commands:
                printed = "python -X utf8 " + " ".join(argv)
                assert guide.count(printed) == 1, printed
                run = subprocess.run([interpreter, "-X", "utf8", *argv], cwd=root, env=environment,
                                     capture_output=True, timeout=180)
                assert run.returncode == 0, (printed, run.stderr.decode("utf8", "replace")[-1800:])
                if row["check"] and argv == row["check"]["args"]:
                    log = run.stderr.decode("utf8")
                    assert sorted(re.findall(r"^(test_\w+) \(.*\.\.\. ok\s*$", log, re.M)) == sorted(row["tests"])
                    assert log.rstrip().endswith("OK")
                invocations.append(dict(command=printed, exit=run.returncode, stdout=fingerprint(run.stdout),
                                        stderr=fingerprint(run.stderr)))
            expected = {name.replace(row["example"]["args"][-1], output, 1): value for name, value in row["outputs"].items()}
            target = root / output
            paths = [target] if target.is_file() else target.rglob("*")
            actual = {p.relative_to(root).as_posix(): fingerprint(p.read_bytes()) for p in paths if p.is_file()}
            assert actual == expected, (row["lab"], actual, expected)
            if row["embedded_checks"]:
                assert read(target)["checks"]["checks"] == row["embedded_checks"]
            return dict(lab=row["lab"], page=row["slug"], commands=invocations, outputs=actual,
                        tests=len(row["tests"]), embedded=len(row["embedded_checks"]))

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(exercise, reference["runs"]))
    return dict(source=base, archive_sha256=checksum[0], members=len(contents), qwen_configs=8,
                versions=versions, stdlib=plain_version, runs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site_root", help="URL including the site base, up to /llm-from-zero/")
    parser.add_argument("cpu", type=Path)
    parser.add_argument("stdlib", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    report = replay(args.site_root, args.cpu.resolve(strict=True), args.stdlib.resolve(strict=True))
    write(args.receipt, report)
    print(len(report["runs"]), sum(row["tests"] for row in report["runs"]),
          sum(len(row["outputs"]) for row in report["runs"]), report["archive_sha256"])
