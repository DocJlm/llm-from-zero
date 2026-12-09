"""Run the reader's actual ZIP in isolation, then try altered evidence and altered input."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

reader = import_module("part16-lab109-step-reader")
HERE = Path(__file__).resolve().parent
LAB = Path("labs/110-diffusion-transformer")
ORIGINAL = Path("research/first-edition-review/part16-lab110/probe-v1")


def audit(archive,wheels):
    with TemporaryDirectory(prefix="dit110-") as tmp:
        root = Path(tmp)
        info = reader.unpack(archive,HERE/"part16-lab110-bundle.json",root)
        def check(script,*args,expected_error=None):
            result = subprocess.run([sys.executable,"-B","-S","-X","utf8",str(LAB/script),*args],
                                    capture_output=True,cwd=root,timeout=120)
            if expected_error:
                assert result.returncode!=0 and expected_error in result.stderr.decode("utf8"),result.stderr
            else:
                result.check_returncode()
                return json.loads(result.stdout)
        first = check("a_read_evidence.py","--group","foundations","--case","1")
        failed = check("a_read_evidence.py","--group","components")
        assert first["saved_completed_checks"]==35 and first["saved_case"]["passed"]
        assert failed["saved_failures"]==len(failed["saved_failures_detail"])==1
        assert not failed["all_saved_reports_passed"] and failed["models_run"]==0
        saved = check("b_verify_probe.py")
        reader.run_from(root,LAB/"b_probe.py","--wheels",wheels.resolve(),"--out","my-probe")
        rerun = check("b_verify_probe.py","--report","my-probe")
        assert saved==rerun
        hashes = {}
        for name in ("layouts.json","controls.json","gradients.json"):
            ref = (root/ORIGINAL/name).read_bytes()
            new = (root/"my-probe"/name).read_bytes()
            assert ref==new, name
            hashes[name] = sha256(new).hexdigest()
        actual = reader.read(root/"my-probe"/"manifest.json")
        previous = reader.read(root/ORIGINAL/"manifest.json")
        for k in ("status","contract_inputs","source_hashes","inputs","models","gradients",
                  "unique_initializers","diagnostic_updates","registered_jobs"):
            assert actual[k]==previous[k]
        env = reader.read(root/"my-probe"/"environment.json")
        refenv = reader.read(root/ORIGINAL/"environment.json")
        assert env==refenv and len(env["packages"])==13
        for target in (ORIGINAL/"gradients.json",LAB/"results/materials-first-v1/train.npy"):
            path = root/target
            raw = path.read_bytes()
            path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            check("b_verify_probe.py",expected_error="Hash mismatch: "+path.name)
            path.write_bytes(raw)
        check("b_verify_probe.py")
        return dict(archive=info,saved_cases=35,retained_historical_failures=1,standard_library_checks=saved,
                    fresh_model_layouts=actual["models"],fresh_probe_updates=actual["diagnostic_updates"],
                    registered_jobs=actual["registered_jobs"],hashes=hashes,same_environment=True,
                    tampered_files_rejected=["gradients.json","train.npy"])


if __name__=="__main__":
    result=audit(Path(sys.argv[1]),Path(sys.argv[2]))
    (HERE/"part16-lab110-reader.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
