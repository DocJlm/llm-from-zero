"""Stage the unmodified training files from the fixed reader ZIP. No old checkpoints."""
from pathlib import Path
import hashlib
import json
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
LAB = Path("labs/121-small-lm-project")
OLD = ROOT/"research/small-lm-project-public-intake-v1/distributed-before-engineering-mode"
ZIP = ROOT/"docs/public"/LAB/"small-lm-project-v3.zip"
PREP = Path("results/data-stage-v2/prepared")
sha = lambda b: hashlib.sha256(b).hexdigest()


def stage(destination):
    assert __debug__ and sha(ZIP.read_bytes()) == "168be0607723379ccff09e309a1bce5ecc380f27daaea26958e476ec102b7f6f"
    fixture = ROOT/LAB/PREP
    source = ROOT/LAB/"results/ddp-cpu-v1/before-execution-sources.json"
    changed, members = [], {}
    target = destination/LAB
    target.mkdir(parents=True)
    with ZipFile(ZIP) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == 239 and z.testzip() is None
        for row in json.loads(source.read_bytes()):
            f = Path(row["path"])
            assert f.parent == LAB
            if sha((ROOT/f).read_bytes()) != row["sha256"]:
                assert sha((OLD/f.name).read_bytes()) == row["sha256"]
                changed.append(f.name)
        assert sorted(changed) == ["distributed-contract-v1.json", "train_distributed_v1.py"]
        inputs = ["audit_cpu_v1.py", "audit_distributed_v1.py", "model_v1.py", "prepare_v1.py",
                  "train_v1.py", "train_distributed_v1.py", "training-contract-v1.json",
                  "profiles-v1.json", "distributed-contract-v1.json"]
        for name in inputs + sorted((PREP/f.name).as_posix() for f in fixture.iterdir()):
            data = z.read((LAB/name).as_posix())
            assert data == (ROOT/LAB/name).read_bytes()
            (target/name).parent.mkdir(exist_ok=True, parents=True)
            (target/name).write_bytes(data)
            members[name] = sha(data)
    runner = "run_cpu_pair.py"
    (target/runner).write_bytes((ROOT/LAB/runner).read_bytes())
    receipt = dict(v3=sha(ZIP.read_bytes()), old_inventory=sha(source.read_bytes()), changed=changed,
                   from_v3=members, added_launcher=sha((target/runner).read_bytes()))
    print(json.dumps(receipt, indent=2))
    (destination/"stage.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("do not disable assertions")
    stage(Path(sys.argv[1]))
