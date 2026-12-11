"""Check the standard-library reader and its exact mean comparison on named Python interpreters."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, read, write

# Compare the original scorer's native floating-point reduction before the reader recomputes the means.
PROBE = """
import json,math,struct,sys
from pathlib import Path
from importlib.metadata import distributions
sys.path.insert(0,'labs/113-unified-multimodal')
import data_eval_v1 as data
scenes,requests=data.load_data(Path('labs/113-unified-multimodal/results/data-v1'))
diffs=[]
for d in sorted(Path('observed').glob('val-*')):
    observed=json.loads((d/'metrics.json').read_bytes())
    actual=data.evaluate(scenes,requests,data.read_lines(d/'predictions.jsonl'),'validation')
    for task in ('R','E'):
        original=observed['tasks'][task]['mse_mean_given_format']
        native=actual['tasks'][task]['mse_mean_given_format']
        if original!=native:
            diffs.append([d.name,task,abs(native-original)/math.ulp(original)])
            actual['tasks'][task]['mse_mean_given_format']=original
    assert actual==observed
print(json.dumps(dict(python=sys.version.split()[0],bits=8*struct.calcsize('P'),packages=[p.metadata['Name'] for p in distributions()],native_differences=diffs)))
"""


def verify(site, interpreters):
    raw = urlopen(site.rstrip("/")+"/labs/checkpoint-selection/checkpoint-selection.zip", timeout=90).read()
    checksum = sha256(raw).hexdigest()
    assert checksum == read(HERE/"selection-steps-observed-archive.json")["sha256"]
    with TemporaryDirectory(prefix="curve-interpreters-") as temp:
        path = Path(temp)
        root = path/"checkpoint-selection"
        with ZipFile(BytesIO(raw)) as z:
            assert all((path/n).resolve().is_relative_to(root) for n in z.namelist())
            z.extractall(path)
        env = {**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONUTF8":"1","PYTHONNOUSERSITE":"1"}
        args = ["-B","-X","utf8","labs/113-unified-multimodal/read_selection_curve.py","--json"]
        probe = root/"native_means.py"
        probe.write_text(PROBE, encoding="utf8")
        def exercise(python):
            info = json.loads(subprocess.check_output([python,"-B",probe], cwd=root,env=env,timeout=360))
            assert not info["packages"]
            output = subprocess.check_output([python,*args],cwd=root,env=env,timeout=360)
            curve = json.loads(output)
            assert curve == read(HERE/"selection-steps-decisions.json")["curve"]
            return {**info, "result_sha256":sha256(output).hexdigest(), "chosen":curve["chosen_step"]}
        with ThreadPoolExecutor(max_workers=2) as pool:
            runs = list(pool.map(exercise, interpreters))
        assert len({r["result_sha256"] for r in runs})==1
        sample = root/"observed/val-0200/sample.json"
        metrics = sample.parent/"metrics.json"
        m = read(metrics)
        number = m["tasks"]["R"]["mse_mean_given_format"]
        m["tasks"]["R"]["mse_mean_given_format"] = math.nextafter(number, math.inf)
        write(metrics,m)
        meta = read(sample); meta["metrics_sha256"] = sha256(metrics.read_bytes()).hexdigest()
        write(sample,meta)
        for python,run in zip(interpreters,runs,strict=True):
            bad = subprocess.run([python,*args],cwd=root,env=env,capture_output=True,timeout=120)
            assert bad.returncode and b"recomputed metrics differ at step 200" in bad.stderr
            run["one_ulp_corruption_rejected"] = True
    return dict(zip_sha256=checksum,real_validation_rows=6720,runs=runs)


if __name__ == "__main__":
    result = verify(sys.argv[1], [Path(p).resolve(strict=True) for p in sys.argv[2:]])
    write(HERE/"selection-steps-stdlib.json",result)
    print([(r["python"],r["bits"],len(r["native_differences"]),r["chosen"]) for r in result["runs"]])
