"""Exercise the documented commands after fetching the 10-checkpoint reader ZIP by HTTP."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write


def fetch(url):
    with urlopen(url, timeout=90) as response:
        return response.read()


def replay(base, plain):
    name = "checkpoint-selection"
    link = base.rstrip("/")+"/labs/"+name+"/"
    file = fetch(link+name+".zip")
    checksum = sha256(file).hexdigest()
    manifest = read(HERE/"selection-steps-observed-archive.json")
    assert checksum == manifest["sha256"] and fetch(link+"SHA256SUMS.txt").decode().split() == [checksum,name+".zip"]
    with TemporaryDirectory(prefix="ten-reader-") as tmp:
        output = Path(tmp)
        with ZipFile(BytesIO(file)) as zip:
            assert len(zip.namelist()) == len(set(zip.namelist())) == manifest["members"]
            for item in zip.infolist():
                p = output/item.filename
                assert p.resolve().is_relative_to(output/name) and not item.is_dir()
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(zip.read(item))
        root = output/name
        origin = read(root/"ORIGIN.json")
        assert origin["original_sample_sha256"] == manifest["original_sample_sha256"]
        for f in (root/"labs").rglob("*"):
            if f.is_file():
                assert f.read_bytes() == (ROOT/f.relative_to(root)).read_bytes()
        env = {**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1","PYTHONUTF8":"1","CUDA_VISIBLE_DEVICES":"",
               "OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1"}
        def run(python, args):
            return subprocess.check_output([python,*args],env=env,cwd=root,timeout=180)
        no_packages = json.loads(run(plain,["-c","import json,sys,importlib.metadata as m;print(json.dumps([sys.version.split()[0],[p.name for p in m.distributions()]]))"]))
        assert not no_packages[1]
        cmds = [shlex.split(line)[1:] for line in (root/"START.txt").read_text("utf8").splitlines() if line.startswith("python ")]
        first, second = cmds
        printed = run(plain,first).decode("utf8")
        computed = json.loads(run(plain,[*first,"--json"]))
        source = read(HERE/"selection-steps-decisions.json")
        assert computed == source["curve"]
        run(sys.executable,second)
        decision = read(root/"chosen/selection.json")
        assert decision["chosen"]["step"] == computed["chosen_step"] and len(decision["all_candidates"]) == 10
        assert (root/decision["chosen"]["checkpoint"]).is_file()
        for checkpoint in decision["all_candidates"]:
            assert digest(root/checkpoint["checkpoint"]) == checkpoint["checkpoint_sha256"]
        demo = json.loads(run(sys.executable,["-B","labs/113-unified-multimodal/check_selection_schedule.py"]))
        assert len(demo["cases"])==10 and sum(c["accepted"] for c in demo["cases"])==2
        return dict(base=base, zip_sha256=checksum, zip_members=manifest["members"], stdlib_environment=no_packages,
                    table_sha256=sha256(printed.encode()).hexdigest(), real_chosen=decision["chosen"]["step"],
                    validation_steps=decision["validation_checkpoints"], real_requests=manifest["prediction_rows"],
                    reconstruction_and_image_tensors=manifest["raw_tensors"], eligibility_fixture_cases=demo["cases"])


if __name__ == "__main__":
    result = replay(sys.argv[1],Path(sys.argv[2]).resolve(strict=True))
    write(Path(sys.argv[3]),result)
    print(result["real_chosen"],result["real_requests"],result["zip_members"])
